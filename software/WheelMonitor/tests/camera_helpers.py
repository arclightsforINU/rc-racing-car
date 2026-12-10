"""Test-side camera pieces: synthetic frames, a fake CameraService, and a small HTTP server that
speaks the CameraWebServer API (used by the tests and by tools/screenshots.py)."""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np

from carcam.snapshot import OFF, CameraSnapshot, WifiStatus
from carcam.mjpeg import jpeg_size

BOUNDARY = "123456789000000000000987654321"


def road_scene(width: int = 640, height: int = 480, phase: float = 0.0) -> np.ndarray:
    """A BGR picture of a road seen from low in front of a small car: sky, hills, tarmac with lane
    lines running to the horizon, a cone on each side."""
    image = np.zeros((height, width, 3), np.uint8)
    horizon = int(height * 0.42)
    sky = np.linspace((235, 190, 140), (250, 225, 190), horizon).astype(np.uint8)  # BGR, light blue to pale
    image[:horizon] = sky[:, None, :]
    image[horizon:] = (70, 110, 80)                                              # grass
    hills = np.array([[0, horizon], [0, horizon - height // 12], [width // 4, horizon - height // 9],
                      [width // 2, horizon - height // 14], [width * 3 // 4, horizon - height // 8],
                      [width, horizon - height // 12], [width, horizon]], np.int32)
    cv2.fillPoly(image, [hills], (95, 130, 85))
    vanishing = width // 2
    road = np.array([[vanishing - width // 40, horizon], [vanishing + width // 40, horizon],
                     [width + width // 4, height], [-width // 4, height]], np.int32)
    cv2.fillPoly(image, [road], (88, 88, 92))
    for side in (-1, 1):
        edge = np.array([[vanishing + side * width // 40, horizon],
                         [vanishing + side * (width // 40 + 2), horizon],
                         [width // 2 + side * (width * 3 // 4 + 14), height],
                         [width // 2 + side * (width * 3 // 4 - 14), height]], np.int32)
        cv2.fillPoly(image, [edge], (235, 235, 235))
    for step in range(12):
        near = ((step + phase) % 12) / 12
        far = near + 0.045
        y0, y1 = horizon + int((height - horizon) * near ** 2), horizon + int((height - horizon) * far ** 2)
        w0, w1 = max(1, int(2 + 14 * near ** 2)), max(1, int(2 + 14 * far ** 2))
        dash = np.array([[vanishing - w0, y0], [vanishing + w0, y0], [vanishing + w1, y1], [vanishing - w1, y1]], np.int32)
        cv2.fillPoly(image, [dash], (190, 215, 235))
    for side, near in ((-1, 0.55), (1, 0.8)):
        x = vanishing + side * int(width * 0.55 * near)
        y = horizon + int((height - horizon) * near ** 2)
        size = max(4, int(height * 0.09 * near))
        cone = np.array([[x - size // 2, y], [x + size // 2, y], [x, y - size]], np.int32)
        cv2.fillPoly(image, [cone], (40, 110, 235))
    return cv2.GaussianBlur(image, (3, 3), 0)


def encode_jpeg(image: np.ndarray, quality: int = 85) -> bytes:
    ok, data = cv2.imencode(".jpg", image, (cv2.IMWRITE_JPEG_QUALITY, quality))
    assert ok
    return data.tobytes()


def numbered_jpeg(number: int, width: int = 160, height: int = 120) -> bytes:
    """A frame whose mean colour encodes `number` (0-255), so a test can tell frames apart after decoding."""
    return encode_jpeg(np.full((height, width, 3), number, np.uint8), quality=95)


def frame_number(jpeg: bytes) -> int:
    return int(round(float(cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR).mean())))


def part(jpeg: bytes, with_length: bool = True, boundary: str = BOUNDARY) -> bytes:
    header = f"\r\n--{boundary}\r\nContent-Type: image/jpeg\r\n"
    if with_length:
        header += f"Content-Length: {len(jpeg)}\r\n"
    return (header + "X-Timestamp: 1.000000\r\n\r\n").encode() + jpeg


class FakeCamera:
    """A CameraLike that shows `shot` and records what the Cockpit asked of it."""

    def __init__(self, shot: Optional[CameraSnapshot] = None) -> None:
        self.shot = shot or CameraSnapshot()
        self.targets: List[Optional[str]] = []
        self.recordings: List[Optional[Path]] = []
        self.controls: List[tuple] = []
        self.joins = 0
        self.closed = False

    def set_target(self, host):
        self.targets.append(host)

    def set_recording(self, stem):
        self.recordings.append(stem)

    def set_control(self, name, value):
        self.controls.append((name, value))

    def join_wifi(self):
        self.joins += 1

    def snapshot(self):
        return self.shot

    def latest_bgr(self):
        return None

    def close(self):
        self.closed = True


def live_snapshot(jpeg: Optional[bytes] = None, **fields) -> CameraSnapshot:
    jpeg = jpeg if jpeg is not None else encode_jpeg(road_scene())
    width, height = jpeg_size(jpeg)
    values = dict(state="live", jpeg=jpeg, frame=1, width=width, height=height, fps=24.0, age_ms=40)
    values.update(fields)
    return CameraSnapshot(**values)


class CameraServer:
    """The camera's HTTP API on one local port: /status, /control, /stream.

    frames: the JPEGs sent in turn on /stream; with_length: whether parts carry Content-Length;
    chunked: send the stream with Transfer-Encoding: chunked, as the firmware does;
    drop_after: close each stream after that many frames (None: keep going); status: the /status
    JSON; control_codes: status code per variable name (default 200).
    """

    def __init__(self, frames: List[bytes], fps: float = 50.0, with_length: bool = True,
                 drop_after: Optional[int] = None, status: Optional[Dict] = None, chunked: bool = False) -> None:
        self.frames = frames
        self.fps = fps
        self.with_length = with_length
        self.chunked = chunked
        self.drop_after = drop_after
        self.status = status if status is not None else {"framesize": 10, "quality": 12, "brightness": 0,
                                                         "hmirror": 0, "vflip": 0, "led_intensity": 0}
        self.control_codes: Dict[str, int] = {}
        self.controls: List[tuple] = []
        self.streams = 0
        self.stopped = False
        # (status code, content type, body) answered on /stream instead of the video, or None.
        self.stream_override: Optional[tuple] = None
        server = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def do_GET(self):
                path, _, query = self.path.partition("?")
                {"/status": server._status, "/control": server._control, "/stream": server._stream}.get(
                    path, server._missing)(self, query)

        self._http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._http.daemon_threads = True
        self.port = self._http.server_address[1]
        threading.Thread(target=self._http.serve_forever, daemon=True).start()

    def close(self) -> None:
        """Stops serving: open streams end and no new connection is accepted."""
        self.stopped = True
        self._http.shutdown()
        self._http.server_close()

    def _missing(self, handler, query):
        handler.send_error(404)

    def _status(self, handler, query):
        body = json.dumps(self.status).encode()
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    def _control(self, handler, query):
        values = dict(pair.split("=", 1) for pair in query.split("&"))
        name, value = values["var"], int(values["val"])
        code = self.control_codes.get(name, 200)
        if code == 200:
            self.controls.append((name, value))
            self.status = {**self.status, name: value}
        handler.send_response(code)
        handler.send_header("Content-Length", "0")
        handler.end_headers()

    def _stream(self, handler, query):
        self.streams += 1
        if self.stream_override is not None:
            code, kind, body = self.stream_override
            handler.send_response(code)
            handler.send_header("Content-Type", kind)
            handler.send_header("Content-Length", str(len(body)))
            handler.end_headers()
            handler.wfile.write(body)
            return
        handler.send_response(200)
        handler.send_header("Content-Type", f"multipart/x-mixed-replace;boundary={BOUNDARY}")
        if self.chunked:
            handler.send_header("Transfer-Encoding", "chunked")
        handler.end_headers()
        sent = 0
        try:
            while not self.stopped and (self.drop_after is None or sent < self.drop_after):
                data = part(self.frames[sent % len(self.frames)], self.with_length)
                handler.wfile.write(b"%x\r\n%s\r\n" % (len(data), data) if self.chunked else data)
                handler.wfile.flush()
                sent += 1
                time.sleep(1 / self.fps)
            if self.chunked:
                handler.wfile.write(b"0\r\n\r\n")
        except OSError:
            pass
        handler.close_connection = True


__all__ = ["CameraServer", "FakeCamera", "WifiStatus", "OFF", "encode_jpeg", "frame_number", "live_snapshot",
           "numbered_jpeg", "part", "road_scene"]
