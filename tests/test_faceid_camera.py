import sys
import threading
import time
import types

import numpy as np
import pytest

from faceid import camera as camera_module
from faceid.camera import OPEN_FAILED, READ_FAILED, Camera

FRAME = np.full((4, 6, 3), 7, dtype=np.uint8)


def fake_cv2(openable, opened_with):
    """openable: backend constants that open; every other backend fails to open."""
    class VideoCapture:
        def __init__(self, index, backend):
            opened_with.append((index, backend))
            self._open = backend in openable
            self.released = threading.Event()
            self.props = {}
            self.reads = 0

        def isOpened(self):
            return self._open

        def set(self, prop, value):
            self.props[prop] = value
            return True

        def read(self):
            self.reads += 1
            time.sleep(0.002)
            return True, FRAME.copy()

        def release(self):
            self.released.set()

    return types.SimpleNamespace(
        VideoCapture=VideoCapture, CAP_AVFOUNDATION=1200, CAP_MSMF=1400, CAP_DSHOW=700, CAP_ANY=0,
        CAP_PROP_FRAME_WIDTH=3, CAP_PROP_FRAME_HEIGHT=4)


def wait_for(predicate):
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return False


@pytest.fixture
def platform(monkeypatch):
    def choose(name, openable):
        opened_with = []
        monkeypatch.setattr(sys, "platform", name)
        monkeypatch.setitem(sys.modules, "cv2", fake_cv2(openable, opened_with))
        return opened_with
    return choose


def test_mac_uses_avfoundation_only(platform):
    opened_with = platform("darwin", {1200})
    camera = Camera(index=2)
    assert camera.open()
    assert opened_with == [(2, 1200)]
    camera.close()


def test_windows_uses_msmf_and_falls_back_to_dshow_only_when_it_fails(platform):
    opened_with = platform("win32", {1400, 700})
    camera = Camera()
    assert camera.open()
    assert opened_with == [(0, 1400)]
    camera.close()
    opened_with = platform("win32", {700})
    camera = Camera()
    assert camera.open()
    assert opened_with == [(0, 1400), (0, 700)]
    camera.close()


def test_open_failure_is_reported_on_every_backend(platform):
    opened_with = platform("win32", set())
    camera = Camera()
    assert not camera.open()
    assert camera.error == OPEN_FAILED
    assert len(opened_with) == 2


def test_latest_returns_the_newest_frame_with_the_injected_clock_time(platform):
    platform("darwin", {1200})
    times = iter(range(1, 10_000))
    camera = Camera(clock=lambda: float(next(times)))
    assert camera.latest() is None
    assert camera.open()
    assert wait_for(lambda: camera.latest() is not None)
    first = camera.latest()
    assert np.array_equal(first[0], FRAME)
    assert wait_for(lambda: camera.latest()[1] > first[1])
    camera.close()
    assert camera.latest() is None and camera.error == ""


def test_close_stops_the_reader_and_the_camera_can_be_reopened(platform):
    platform("darwin", {1200})
    camera = Camera()
    assert camera.open()
    wait_for(lambda: camera.latest() is not None)
    capture_thread = camera._thread
    camera.close()
    assert not capture_thread.is_alive()
    assert camera.open()
    camera.close()


def test_a_camera_that_stops_delivering_sets_an_error(platform, monkeypatch):
    platform("darwin", {1200})
    cv2 = sys.modules["cv2"]
    cv2.VideoCapture.read = lambda self: (False, None)
    monkeypatch.setattr(camera_module, "MAX_FAILED_READS", 3)
    camera = Camera()
    assert camera.open()
    assert wait_for(lambda: camera.error == READ_FAILED)
    camera.close()


def test_without_opencv_open_says_so(monkeypatch):
    monkeypatch.setitem(sys.modules, "cv2", None)
    camera = Camera()
    assert not camera.open()
    assert camera.error == camera_module.NOT_INSTALLED
