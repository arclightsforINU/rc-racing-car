"""Runs the camera and one sign-in flow on a worker thread and hands the UI the latest result.

The UI thread only calls start_*, stop() and snapshot(). The camera is opened when a flow starts
and closed when it ends, so the camera light is on only while signing in or enrolling.
"""
from __future__ import annotations

import dataclasses
import threading
from dataclasses import dataclass
from typing import Callable, Mapping, Optional, Protocol, Sequence, Tuple

import numpy as np

from .flows import Enrollment, FlowView, Recognition
from .observation import FrameAnalyser

PROCESS_FPS = 15.0
IDLE_WAIT_S = 0.01
JOIN_S = 5.0
PREVIEW_MAX_WIDTH = 640


class CameraLike(Protocol):
    error: str

    def open(self) -> bool: ...
    def latest(self) -> Optional[Tuple[np.ndarray, float]]: ...
    def close(self) -> None: ...


class Flow(Protocol):
    finished: bool

    def feed(self, frame_bgr: np.ndarray, now: float) -> FlowView: ...


class Engine(FrameAnalyser, Protocol):
    def available(self) -> Tuple[bool, str]: ...


@dataclass(frozen=True)
class Snapshot:
    """view and preview describe the same frame. preview is RGB uint8, at most PREVIEW_MAX_WIDTH
    wide, mirrored like a mirror; view.box and view.landmarks are in the coordinates of that
    mirrored preview. error is "" unless the camera or the engine failed."""
    view: Optional[FlowView]
    preview: Optional[np.ndarray]
    error: str
    running: bool


def make_preview(frame_bgr: np.ndarray) -> np.ndarray:
    step = -(-frame_bgr.shape[1] // PREVIEW_MAX_WIDTH)
    return np.ascontiguousarray(frame_bgr[::step, ::-step, ::-1])


def _mirrored(view: FlowView) -> FlowView:
    if view.box is None:
        return view
    x, y, w, h = view.box
    return dataclasses.replace(
        view, box=(1.0 - x - w, y, w, h),
        landmarks=tuple((1.0 - px, py) for px, py in view.landmarks))


class FaceService:
    def __init__(self, engine: Engine, camera_factory: Callable[[], CameraLike],
                 clock: Callable[[], float]) -> None:
        self._engine = engine
        self._camera_factory = camera_factory
        self._clock = clock
        self._lock = threading.Lock()
        self._snapshot = Snapshot(None, None, "", False)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def available(self) -> Tuple[bool, str]:
        return self._engine.available()

    def start_enrollment(self, existing_enrolled: Mapping[str, Sequence[np.ndarray]]) -> None:
        self._start(lambda now: Enrollment(self._engine, existing_enrolled, now))

    def start_recognition(self, enrolled: Mapping[str, Sequence[np.ndarray]]) -> None:
        self._start(lambda now: Recognition(self._engine, enrolled, now))

    def stop(self) -> None:
        self._stop.set()
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.join(JOIN_S)

    def snapshot(self) -> Snapshot:
        with self._lock:
            return self._snapshot

    def _start(self, make_flow: Callable[[float], Flow]) -> None:
        self.stop()
        self._stop = threading.Event()
        self._publish(Snapshot(None, None, "", True))
        self._thread = threading.Thread(target=self._run, args=(make_flow, self._stop),
                                        name="faceid-service", daemon=True)
        self._thread.start()

    def _publish(self, snapshot: Snapshot) -> None:
        with self._lock:
            self._snapshot = snapshot

    def _run(self, make_flow: Callable[[float], Flow], stop: threading.Event) -> None:
        camera = self._camera_factory()
        error = ""
        try:
            error = self._process(camera, make_flow, stop)
        except Exception as exc:  # the worker must end cleanly whatever the engine or camera raise
            error = f"face sign-in failed: {exc}"
        finally:
            camera.close()
        if self._stop is stop:
            self._publish(dataclasses.replace(self.snapshot(), error=error, running=False))

    def _process(self, camera: CameraLike, make_flow: Callable[[float], Flow], stop: threading.Event) -> str:
        ok, reason = self._engine.available()
        if not ok:
            return reason
        if not camera.open():
            return camera.error
        flow = make_flow(self._clock())
        last_stamp: Optional[float] = None
        while not stop.is_set() and not flow.finished:
            item = camera.latest()
            if item is None or item[1] == last_stamp:
                if camera.error:
                    return camera.error
                stop.wait(IDLE_WAIT_S)
                continue
            frame, last_stamp = item
            began = self._clock()
            view = flow.feed(frame, began)
            self._publish(Snapshot(_mirrored(view), make_preview(frame), "", True))
            stop.wait(max(0.0, 1.0 / PROCESS_FPS - (self._clock() - began)))
        return ""
