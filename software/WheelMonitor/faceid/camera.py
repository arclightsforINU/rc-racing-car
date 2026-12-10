"""Webcam capture on a daemon thread that always keeps the newest frame.

The platform backend is chosen here and nowhere else: AVFoundation on macOS, Media Foundation on
Windows with DirectShow as the one fallback when Media Foundation cannot open the device.
Camera permission is the host application's business; OpenCV does not say why an open failed, so
the error text names the usual causes.
"""
from __future__ import annotations

import sys
import threading
import time
from typing import Callable, Optional, Tuple

import numpy as np

# cv2 attribute names, tried in order; "CAP_ANY" is OpenCV's own pick for other platforms.
_BACKENDS = {"darwin": ("CAP_AVFOUNDATION",), "win32": ("CAP_MSMF", "CAP_DSHOW")}
_DEFAULT_BACKENDS = ("CAP_ANY",)

OPEN_FAILED = "camera could not be opened: not authorised, in use by another program, or not found"
READ_FAILED = "camera stopped delivering frames"
NOT_INSTALLED = "opencv is not installed"

MAX_FAILED_READS = 30
CLOSE_JOIN_S = 2.0

Frame = Tuple[np.ndarray, float]


class Camera:
    """latest() returns (BGR frame, capture time on the injected clock), or None before the first
    frame. error is "" while the camera is healthy."""

    def __init__(self, index: int = 0, width: int = 1280, height: int = 720,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.index = index
        self.width = width
        self.height = height
        self._clock = clock
        self._lock = threading.Lock()
        self._latest: Optional[Frame] = None
        self._error = ""
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    @property
    def error(self) -> str:
        with self._lock:
            return self._error

    def open(self) -> bool:
        """Opens the device and starts reading; False with error set when that fails. May block
        while the operating system asks for camera permission."""
        self.close()
        try:
            import cv2
        except ImportError:
            self._set_error(NOT_INSTALLED)
            return False
        capture = self._open_capture(cv2)
        if capture is None:
            self._set_error(OPEN_FAILED)
            return False
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        with self._lock:
            self._latest = None
            self._error = ""
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._read_loop, args=(capture, self._stop),
                                        name="faceid-camera", daemon=True)
        self._thread.start()
        return True

    def _open_capture(self, cv2):
        for name in _BACKENDS.get(sys.platform, _DEFAULT_BACKENDS):
            capture = cv2.VideoCapture(self.index, getattr(cv2, name))
            if capture.isOpened():
                return capture
            capture.release()
        return None

    def latest(self) -> Optional[Frame]:
        with self._lock:
            return self._latest

    def close(self) -> None:
        thread, self._thread = self._thread, None
        self._stop.set()
        if thread is not None:
            thread.join(CLOSE_JOIN_S)
        with self._lock:
            self._latest = None

    def _set_error(self, text: str) -> None:
        with self._lock:
            self._error = text

    def _read_loop(self, capture, stop: threading.Event) -> None:
        failures = 0
        try:
            while not stop.is_set():
                ok, frame = capture.read()
                if not ok:
                    failures += 1
                    if failures >= MAX_FAILED_READS:
                        self._set_error(READ_FAILED)
                        return
                    stop.wait(0.01)
                    continue
                failures = 0
                with self._lock:
                    self._latest = (frame, self._clock())
        finally:
            capture.release()
