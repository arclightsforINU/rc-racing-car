import threading
import time

import numpy as np
import pytest

from faceid import flows
from faceid.flows import MATCHED
from faceid.matching import normalised
from faceid.observation import Observation, Pose
from faceid.service import PREVIEW_MAX_WIDTH, FaceService, make_preview

USER = normalised(np.random.default_rng(5).normal(size=128).astype(np.float32))
BOX = (0.1, 0.2, 0.3, 0.4)
LANDMARKS = ((0.15, 0.3), (0.3, 0.3), (0.22, 0.4), (0.17, 0.5), (0.28, 0.5))
TIMEOUT_S = 5.0


class SteppingClock:
    def __init__(self):
        self.now = 0.0
        self._lock = threading.Lock()

    def __call__(self):
        with self._lock:
            self.now += 0.01
            return self.now


class ScriptedEngine:
    """Turns the head left, then right, as the frame count grows; always sees USER."""

    def __init__(self, available=(True, "")):
        self._available = available
        self.calls = 0

    def available(self):
        return self._available

    def analyse(self, frame_bgr):
        self.calls += 1
        yaw = 0.0 if self.calls <= flows.RECOGNITION_VOTES else (20.0 if self.calls % 2 else -20.0)
        return Observation(BOX, LANDMARKS, Pose(yaw, 0.0), "", USER)


class FakeCamera:
    def __init__(self, frame, opens=True):
        self.frame = frame
        self.opens = opens
        self.error = "" if opens else "no camera"
        self.closed = threading.Event()
        self._stamp = 0

    def open(self):
        return self.opens

    def latest(self):
        self._stamp += 1
        return self.frame, float(self._stamp)

    def close(self):
        self.closed.set()


def wait_for(predicate):
    deadline = time.monotonic() + TIMEOUT_S
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return False


def two_tone_frame(width=1280, height=720):
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:, : width // 2] = (255, 0, 0)  # BGR blue on the left half
    frame[:, width // 2:] = (0, 0, 255)   # BGR red on the right half
    return frame


def test_preview_is_rgb_mirrored_and_at_most_640_wide():
    preview = make_preview(two_tone_frame())
    assert preview.dtype == np.uint8 and preview.shape == (360, 640, 3)
    assert preview.flags["C_CONTIGUOUS"]
    assert tuple(preview[0, 0]) == (255, 0, 0)    # red, now on the left
    assert tuple(preview[0, -1]) == (0, 0, 255)   # blue, now on the right


def test_preview_of_a_small_frame_keeps_its_size():
    assert make_preview(two_tone_frame(320, 240)).shape == (240, 320, 3)
    assert make_preview(two_tone_frame(641, 480)).shape[1] <= PREVIEW_MAX_WIDTH


def test_recognition_runs_to_matched_and_closes_the_camera():
    camera = FakeCamera(two_tone_frame())
    service = FaceService(ScriptedEngine(), lambda: camera, SteppingClock())
    service.start_recognition({"ann": [USER]})
    assert wait_for(lambda: service.snapshot().view is not None and service.snapshot().view.stage == MATCHED)
    assert wait_for(lambda: camera.closed.is_set())
    assert wait_for(lambda: not service.snapshot().running)
    snapshot = service.snapshot()
    assert snapshot.view.user_id == "ann" and snapshot.error == ""
    assert snapshot.preview.shape == (360, 640, 3)


def test_view_geometry_is_mirrored_to_match_the_preview():
    service = FaceService(ScriptedEngine(), lambda: FakeCamera(two_tone_frame()), SteppingClock())
    service.start_recognition({"ann": [USER]})
    assert wait_for(lambda: service.snapshot().view is not None)
    view = service.snapshot().view
    service.stop()
    x, y, w, h = BOX
    assert view.box == pytest.approx((1.0 - x - w, y, w, h))
    assert view.landmarks[0][0] == pytest.approx(1.0 - LANDMARKS[0][0])
    assert view.landmarks[0][1] == LANDMARKS[0][1]


def test_enrollment_starts_and_stop_ends_it():
    camera = FakeCamera(two_tone_frame())
    service = FaceService(ScriptedEngine(), lambda: camera, SteppingClock())
    service.start_enrollment({})
    assert wait_for(lambda: service.snapshot().view is not None)
    assert service.snapshot().running
    service.stop()
    assert camera.closed.is_set()
    assert not service.snapshot().running


def test_a_camera_that_cannot_open_reports_its_error():
    service = FaceService(ScriptedEngine(), lambda: FakeCamera(two_tone_frame(), opens=False), SteppingClock())
    service.start_recognition({"ann": [USER]})
    assert wait_for(lambda: service.snapshot().error == "no camera")
    assert not service.snapshot().running


def test_missing_models_are_reported_before_the_camera_opens():
    camera = FakeCamera(two_tone_frame())
    engine = ScriptedEngine(available=(False, "missing model files: x"))
    service = FaceService(engine, lambda: camera, SteppingClock())
    assert service.available() == (False, "missing model files: x")
    service.start_recognition({"ann": [USER]})
    assert wait_for(lambda: service.snapshot().error == "missing model files: x")
    assert engine.calls == 0


def test_an_engine_failure_ends_the_worker_with_an_error():
    class BrokenEngine(ScriptedEngine):
        def analyse(self, frame_bgr):
            raise RuntimeError("model exploded")

    camera = FakeCamera(two_tone_frame())
    service = FaceService(BrokenEngine(), lambda: camera, SteppingClock())
    service.start_recognition({"ann": [USER]})
    assert wait_for(lambda: "model exploded" in service.snapshot().error)
    assert camera.closed.is_set()


def test_a_second_start_replaces_the_first_flow():
    service = FaceService(ScriptedEngine(), lambda: FakeCamera(two_tone_frame()), SteppingClock())
    service.start_enrollment({})
    assert wait_for(lambda: service.snapshot().view is not None)
    service.start_recognition({"ann": [USER]})
    assert wait_for(lambda: type(service.snapshot().view).__name__ == "RecognitionView")
    service.stop()
