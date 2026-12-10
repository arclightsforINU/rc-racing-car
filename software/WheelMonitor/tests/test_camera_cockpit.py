from datetime import datetime, timedelta

import pytest

from camera_helpers import FakeCamera, live_snapshot, numbered_jpeg
from carcam import Recorder
from carcam.snapshot import LOST, NO_VIDEO, OFF, REPLAY, CameraSnapshot
from carlink import camera_view
from carlink.car_state import Gear, Status
from carlink.cockpit import Cockpit
from carlink.logger import CsvLogger
from helpers import FakeClock, FakePort, make_state, status_frame
from test_cockpit import FakeWheel
from test_sound import Recorder as AudioRecorder
from wheel import WheelInput

ON = Status.IGNITION


@pytest.fixture
def setup(tmp_path):
    camera, port, clock = FakeCamera(), FakePort(), FakeClock()
    cockpit = Cockpit(WheelInput(FakeWheel()), AudioRecorder(), "", tmp_path / "settings.json", tmp_path / "logs",
                      open_port=lambda device: port, clock=clock, users_path=tmp_path / "users.json",
                      camera_factory=lambda: camera, photo_dir=tmp_path / "photos")
    cockpit.set_setting("port", "COM9")
    yield cockpit, camera, port, clock, tmp_path
    cockpit.close()


def test_the_camera_follows_the_settings(setup):
    cockpit, camera = setup[0], setup[1]
    cockpit.tick()
    assert camera.targets[-1] is None
    cockpit.set_setting("camera", True)
    cockpit.tick()
    assert camera.targets[-1] == "192.168.4.1"
    cockpit.set_setting("camera_host", "10.0.0.7")
    cockpit.tick()
    assert camera.targets[-1] == "10.0.0.7"
    cockpit.set_setting("camera", False)
    cockpit.tick()
    assert camera.targets[-1] is None


def test_the_frame_carries_the_cameras_snapshot(setup):
    cockpit, camera = setup[0], setup[1]
    camera.shot = live_snapshot(frame=7)
    assert cockpit.tick().camera is camera.shot


def test_closing_the_cockpit_closes_the_camera(setup):
    cockpit, camera = setup[0], setup[1]
    cockpit.close()
    assert camera.closed


def test_controls_and_wifi_requests_reach_the_camera(setup):
    cockpit, camera = setup[0], setup[1]
    cockpit.set_camera_control("framesize", 11)
    cockpit.join_camera_wifi()
    assert camera.controls == [("framesize", 11)] and camera.joins == 1


def test_a_photo_saves_the_picture_on_screen(setup):
    cockpit, camera, tmp_path = setup[0], setup[1], setup[4]
    with pytest.raises(ValueError):
        cockpit.take_photo()
    jpeg = numbered_jpeg(99)
    camera.shot = live_snapshot(jpeg)
    cockpit.tick()
    path = cockpit.take_photo()
    assert path.parent == tmp_path / "photos" and path.suffix == ".jpg" and path.read_bytes() == jpeg
    camera.shot = CameraSnapshot(state=LOST, jpeg=jpeg, frame=1, age_ms=5000)     # the last frame before a loss
    cockpit.tick()
    with pytest.raises(ValueError):
        cockpit.take_photo()


# ---------- recording next to the run log ----------

def feed_status(port, count=3):
    for seq in range(1, count + 1):
        port.incoming += status_frame(seq=seq, gear=int(Gear.P), status=int(ON))


def wait_logged(cockpit, port):
    from helpers import wait_for
    feed_status(port)
    assert wait_for(lambda: (cockpit.tick(), cockpit.log_path is not None)[1])


def test_recording_starts_with_the_run_log_under_the_same_stem_and_stops_on_disconnect(setup):
    cockpit, camera, port = setup[:3]
    cockpit.set_setting("camera", True)
    cockpit.connect()
    cockpit.tick()
    assert camera.recordings[-1] is None                 # the log file exists from its first row
    wait_logged(cockpit, port)
    log = cockpit.log_path
    assert camera.recordings[-1] == log.with_suffix("")
    assert camera.recordings[-1].name.startswith("run_")
    cockpit.disconnect()
    cockpit.tick()
    assert camera.recordings[-1] is None


def test_no_recording_without_the_camera_setting(setup):
    cockpit, camera, port = setup[:3]
    cockpit.connect()
    wait_logged(cockpit, port)
    assert all(stem is None for stem in camera.recordings)


# ---------- the alert ----------

def lost(seconds):
    return CameraSnapshot(state=LOST, age_ms=round(seconds * 1000), error="closed")


def test_camera_lost_is_raised_after_two_seconds_and_only_with_the_setting_on(setup):
    cockpit, camera = setup[0], setup[1]
    camera.shot = lost(3)
    assert [a.key for a in cockpit.tick().alerts] == []           # setting off
    cockpit.set_setting("camera", True)
    assert [a.key for a in cockpit.tick().alerts] == ["camera_lost"]
    camera.shot = lost(1.5)
    setup[3].advance(0.02)
    assert "camera_lost" in [a.key for a in cockpit.tick().alerts]   # held by the clear delay, not re-raised
    camera.shot = live_snapshot()
    setup[3].advance(1.5)
    assert [a.key for a in cockpit.tick().alerts] == []


def test_a_stream_that_was_never_live_does_not_raise_it(setup):
    cockpit, camera = setup[0], setup[1]
    cockpit.set_setting("camera", True)
    camera.shot = CameraSnapshot(state="error", error="refused", age_ms=None)
    assert cockpit.tick().alerts == ()


# ---------- replay ----------

def write_run(directory, with_video):
    start = datetime(2026, 12, 7, 14, 30, 0)
    ticks = iter(start + timedelta(seconds=i * 0.5) for i in range(40))
    logger = CsvLogger(directory, now=lambda: next(ticks))
    for seq in range(20):
        logger.write(make_state(seq=seq, gear=Gear.FIRST, status=ON, output=10), (0x8000, 0, 0, 0, 0xFFFF))
    stem = logger.path.with_suffix("")
    logger.close()
    if with_video:
        recorder = Recorder(stem)
        for second in range(0, 10):
            recorder.add(numbered_jpeg(20 + 20 * second), start + timedelta(seconds=second))
        recorder.close()
    return logger.path


def test_a_replay_shows_the_recorded_video_at_the_position_and_stops_the_stream(setup):
    cockpit, camera, tmp_path = setup[0], setup[1], setup[4]
    cockpit.set_setting("camera", True)
    camera.shot = live_snapshot()
    cockpit.open_run(write_run(tmp_path / "runs", with_video=True))
    cockpit.seek(4.2)
    frame = cockpit.tick()
    assert not frame.live and frame.camera.state == REPLAY
    from camera_helpers import frame_number
    assert abs(frame_number(frame.camera.jpeg) - (20 + 20 * 4)) <= 6
    assert camera.targets[-1] is None and camera.recordings[-1] is None
    cockpit.seek(8.0)
    assert abs(frame_number(cockpit.tick().camera.jpeg) - (20 + 20 * 8)) <= 6


def test_a_replay_without_video_says_so_and_the_live_camera_returns_after_it(setup):
    cockpit, camera, tmp_path = setup[0], setup[1], setup[4]
    cockpit.set_setting("camera", True)
    camera.shot = live_snapshot()
    cockpit.open_run(write_run(tmp_path / "runs", with_video=False))
    assert cockpit.tick().camera.state == NO_VIDEO
    cockpit.close_run()
    frame = cockpit.tick()
    assert frame.live and frame.camera is camera.shot and camera.targets[-1] == "192.168.4.1"


def test_a_replay_alerts_nothing_about_a_lost_camera(setup):
    cockpit, camera, tmp_path = setup[0], setup[1], setup[4]
    cockpit.set_setting("camera", True)
    camera.shot = lost(30)
    cockpit.open_run(write_run(tmp_path / "runs", with_video=True))
    assert "camera_lost" not in [a.key for a in cockpit.tick().alerts]


# ---------- the UI map ----------

def test_the_ui_map_never_shows_a_picture_or_number_that_was_not_measured(setup):
    cockpit, camera = setup[0], setup[1]
    off = camera_view.camera_map(cockpit.tick(), cockpit.settings, 5)
    assert off["state"] == OFF and off["frame"] == 0 and off["fps"] is None and off["ageMs"] is None
    assert off["settings"] == {"framesize": None, "quality": None, "brightness": None, "hmirror": None,
                               "vflip": None, "ledIntensity": None}
    camera.shot = live_snapshot(frame=3, settings={"framesize": 10, "hmirror": 1, "vflip": 0, "led_intensity": 64})
    live = camera_view.camera_map(cockpit.tick(), cockpit.settings, 5)
    assert live["frame"] == 5 and live["fps"] == 24.0 and (live["width"], live["height"]) == (640, 480)
    assert live["settings"]["framesize"] == 10 and live["settings"]["hmirror"] is True
    assert live["settings"]["vflip"] is False and live["settings"]["ledIntensity"] == 64
    assert live["settings"]["quality"] is None
    camera.shot = CameraSnapshot(state=LOST, jpeg=numbered_jpeg(1), frame=9, error="gone", age_ms=5000)
    stale = camera_view.camera_map(cockpit.tick(), cockpit.settings, 5)
    assert stale["state"] == LOST and stale["frame"] == 0 and stale["error"] == "gone"
