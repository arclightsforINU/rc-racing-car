"""Keeps the ESP32-CAM's video stream open on a worker thread and hands the UI the latest frame.

The UI thread only calls set_target(), set_recording(), set_control(), join_wifi() and snapshot();
none of them waits for the network. The camera serves one stream client at a time, so this is the
only reader: it holds one /stream connection and reopens it every RETRY_S after a failure. Frames
are kept as the JPEG the camera sent; decoding happens where a frame is shown or recorded.
"""
from __future__ import annotations

import http.client
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from types import MappingProxyType
from typing import Callable, Deque, Dict, Optional, Protocol, Tuple

import cv2
import numpy as np

from .api import CameraError, fetch_status, open_stream, send_control
from .mjpeg import MjpegParser, jpeg_size
from .recording import Recorder
from .snapshot import CONNECTING, ERROR, LIVE, LOST, OFF, CameraSnapshot
from .wifi import WifiJoiner

API_PORT = 80
STREAM_PORT = 81
RETRY_S = 2.0
# Longest silence tolerated on a socket: a stream that stops delivering for this long is lost.
TIMEOUT_S = 2.0
FPS_WINDOW_S = 2.0
CHUNK_BYTES = 64 * 1024
JOIN_S = 1.0


class CameraLike(Protocol):
    """What the Cockpit needs from a camera; tests and tools/screenshots.py provide fakes."""

    def set_target(self, host: Optional[str]) -> None: ...
    def set_recording(self, stem: Optional[Path]) -> None: ...
    def set_control(self, name: str, value: int) -> None: ...
    def join_wifi(self) -> None: ...
    def snapshot(self) -> CameraSnapshot: ...
    def latest_bgr(self) -> Optional[Tuple[np.ndarray, int]]: ...
    def close(self) -> None: ...


class _Run:
    """One start() of the service: its stop flag, the wake-up of the control worker and the open
    stream socket (so stopping can interrupt a blocked read)."""

    def __init__(self, host: str) -> None:
        self.host = host
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.stream = None

    def end(self) -> None:
        self.stop.set()
        self.wake.set()
        stream = self.stream
        if stream is not None and stream.sock is not None:
            try:
                stream.sock.shutdown(2)
            except OSError:
                pass  # already closed by the reader


class CameraService:
    def __init__(self, api_port: int = API_PORT, stream_port: int = STREAM_PORT,
                 clock: Callable[[], float] = time.monotonic, wall: Callable[[], float] = time.time,
                 retry_s: float = RETRY_S, timeout_s: float = TIMEOUT_S,
                 wifi: Optional[WifiJoiner] = None) -> None:
        self._api_port = api_port
        self._stream_port = stream_port
        self._clock = clock
        self._wall = wall
        self._retry_s = retry_s
        self._timeout_s = timeout_s
        self._wifi = WifiJoiner() if wifi is None else wifi
        self._lock = threading.Lock()
        self._run: Optional[_Run] = None
        self._recorder: Optional[Recorder] = None
        self._pending: Dict[str, int] = {}
        self._refresh = False
        self._reset()

    def _reset(self) -> None:
        self._state = OFF
        self._error = ""
        self._jpeg: Optional[bytes] = None
        self._counter = 0
        self._size = (None, None)
        self._arrivals: Deque[float] = deque(maxlen=128)
        self._last_at: Optional[float] = None
        self._settings: Dict[str, int] = {}
        self._control_error = ""
        self._decoded: Optional[Tuple[np.ndarray, int]] = None

    # ---------- what the UI calls ----------

    def set_target(self, host: Optional[str]) -> None:
        """Streams from `host`, or stops for None. Asking for the host already in use does nothing."""
        with self._lock:
            current = self._run
            if (current.host if current else None) == host:
                return
            self._run = None if host is None else _Run(host)
            self._reset()
            self._state = OFF if host is None else CONNECTING
            started = self._run
        if current is not None:
            current.end()
        if host is None:
            self.set_recording(None)
            return
        threading.Thread(target=self._stream_loop, args=(started,), name="camera-stream", daemon=True).start()
        threading.Thread(target=self._control_loop, args=(started,), name="camera-control", daemon=True).start()

    def set_recording(self, stem: Optional[Path]) -> None:
        """Records the frames to <stem>.avi and <stem>.frames.csv, or stops for None. The same stem again
        does nothing."""
        with self._lock:
            old = self._recorder
            if (old.stem if old else None) == stem:
                return
            self._recorder = None if stem is None else Recorder(stem)
        if old is not None:
            old.close()

    def set_control(self, name: str, value: int) -> None:
        """Sends /control?var=name&val=value on the control thread and then reads /status again; the
        newest value of a name wins when several are queued. Ignored while the camera is off."""
        with self._lock:
            run = self._run
            if run is None:
                return
            self._pending[name] = value
        run.wake.set()

    def join_wifi(self) -> None:
        self._wifi.join()

    def snapshot(self) -> CameraSnapshot:
        now = self._clock()
        with self._lock:
            recorder = self._recorder
            window = [t for t in self._arrivals if now - t <= FPS_WINDOW_S]
            span = window[-1] - window[0] if window else 0.0
            live = self._state == LIVE
            return CameraSnapshot(
                state=self._state, jpeg=self._jpeg, frame=self._counter, width=self._size[0],
                height=self._size[1], fps=round((len(window) - 1) / span, 1) if live and span > 0 else None,
                age_ms=None if self._last_at is None else round((now - self._last_at) * 1000),
                error=self._error, settings=MappingProxyType(dict(self._settings)),
                control_error=self._control_error, recording=recorder is not None and not recorder.error,
                record_error=recorder.error if recorder else "", wifi=self._wifi.status())

    def latest_bgr(self) -> Optional[Tuple[np.ndarray, int]]:
        """The newest frame decoded to BGR (OpenCV's channel order) and its frame counter, or None before
        the first frame or when it does not decode. Callers share one decode per frame, so the array is
        read-only; copy it to change it."""
        with self._lock:
            jpeg, counter, decoded = self._jpeg, self._counter, self._decoded
        if jpeg is None:
            return None
        if decoded is not None and decoded[1] == counter:
            return decoded
        image = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return None
        image.flags.writeable = False
        self._decoded = (image, counter)
        return self._decoded

    def close(self) -> None:
        self.set_target(None)

    # ---------- the stream thread ----------

    def _current(self, run: _Run) -> bool:
        return self._run is run

    def _stream_loop(self, run: _Run) -> None:
        while not run.stop.is_set():
            try:
                self._read_stream(run)
                reason = "the camera closed the stream"
            except CameraError as error:
                reason = str(error)
            if run.stop.is_set():
                return
            with self._lock:
                if not self._current(run):
                    return
                self._state = LOST if self._counter else ERROR
                self._error = reason
            run.stop.wait(self._retry_s)

    def _read_stream(self, run: _Run) -> None:
        connection, response = open_stream(run.host, self._stream_port, self._timeout_s)
        run.stream = connection
        parser = MjpegParser()
        announced = False
        try:
            while True:
                try:
                    chunk = response.read1(CHUNK_BYTES)
                except (OSError, http.client.HTTPException) as error:  # a timeout, a reset, IncompleteRead
                    raise CameraError(str(error) or type(error).__name__) from None
                if not chunk:
                    return
                for jpeg in parser.feed(chunk):
                    if not self._publish(run, jpeg):
                        return
                    if not announced:
                        announced = True
                        self._request_refresh(run)
        finally:
            connection.close()

    def _publish(self, run: _Run, jpeg: bytes) -> bool:
        """Records a frame as the newest; False when this run has been replaced."""
        now = self._clock()
        with self._lock:
            if not self._current(run):
                return False
            self._state, self._error = LIVE, ""
            self._jpeg, self._counter = jpeg, self._counter + 1
            self._size = jpeg_size(jpeg) or (None, None)
            self._arrivals.append(now)
            self._last_at = now
            recorder = self._recorder
        if recorder is not None:
            recorder.add(jpeg, datetime.fromtimestamp(self._wall()))
        return True

    # ---------- the control thread ----------

    def _request_refresh(self, run: _Run) -> None:
        with self._lock:
            self._refresh = True
        run.wake.set()

    def _control_loop(self, run: _Run) -> None:
        while True:
            run.wake.wait()
            if run.stop.is_set():
                return
            run.wake.clear()
            with self._lock:
                pending, self._pending = self._pending, {}
                refresh, self._refresh = self._refresh, False
            if pending or refresh:
                self._apply(run, pending)

    def _apply(self, run: _Run, pending: Dict[str, int]) -> None:
        error = ""
        for name, value in pending.items():
            try:
                send_control(run.host, self._api_port, name, value, self._timeout_s)
            except CameraError as failure:
                error = f"{name}: {failure}"
        settings: Optional[Dict[str, int]] = None
        try:
            settings = fetch_status(run.host, self._api_port, self._timeout_s)
        except CameraError as failure:
            error = error or f"status: {failure}"
        with self._lock:
            if not self._current(run):
                return
            self._control_error = error
            if settings is not None:
                self._settings = settings
