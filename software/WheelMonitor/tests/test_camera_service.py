import csv
import socket
import time

import pytest

from camera_helpers import CameraServer, frame_number, numbered_jpeg, road_scene, encode_jpeg
from carcam import CameraService, FrameReader, frames_path, save_photo, video_path
from carcam.snapshot import CONNECTING, ERROR, LIVE, LOST, OFF
from helpers import wait_for

FRAMES = [numbered_jpeg(n) for n in (30, 130, 230)]


@pytest.fixture
def server():
    started = []

    def make(**options):
        camera = CameraServer(options.pop("frames", FRAMES), **options)
        started.append(camera)
        return camera

    yield make
    for camera in started:
        camera.close()


@pytest.fixture
def make_service():
    made = []

    def make(camera, **options):
        service = CameraService(api_port=camera.port, stream_port=camera.port, retry_s=0.1, timeout_s=0.5, **options)
        made.append(service)
        return service

    yield make
    for service in made:
        service.close()


def closed_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def test_a_service_that_was_never_started_is_off():
    snapshot = CameraService().snapshot()
    assert snapshot.state == OFF and snapshot.jpeg is None and snapshot.frame == 0
    assert snapshot.fps is None and snapshot.age_ms is None


@pytest.mark.parametrize("options", [dict(), dict(with_length=False), dict(chunked=True), dict(chunked=True, with_length=False)])
def test_frames_arrive_with_size_rate_and_age(server, make_service, options):
    camera = server(**options)
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert service.snapshot().state == CONNECTING
    assert wait_for(lambda: service.snapshot().frame >= 8)
    snapshot = service.snapshot()
    assert snapshot.state == LIVE and snapshot.error == ""
    assert (snapshot.width, snapshot.height) == (160, 120)
    assert snapshot.jpeg in FRAMES
    assert 10 < snapshot.fps < 120          # the server sends 50 frames a second
    assert 0 <= snapshot.age_ms < 500
    assert snapshot.lost_for_s is None


def test_a_dropped_stream_is_lost_then_reopened(server, make_service):
    camera = server(drop_after=3, fps=100)
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: camera.streams >= 3)          # it reconnected on its own, more than once
    assert wait_for(lambda: service.snapshot().frame >= 7)
    assert service.snapshot().state in (LIVE, LOST)


def test_losing_a_live_stream_reports_lost_with_a_growing_age(server, make_service):
    camera = server(fps=100)
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().state == LIVE)
    camera.close()
    assert wait_for(lambda: service.snapshot().state == LOST)
    first = service.snapshot()
    assert first.error and first.lost_for_s is not None
    time.sleep(0.15)
    assert service.snapshot().age_ms > first.age_ms


def test_a_camera_that_never_answers_is_an_error_with_the_reason(make_service):
    service = CameraService(api_port=closed_port(), stream_port=closed_port(), retry_s=0.05, timeout_s=0.3)
    service.set_target("127.0.0.1")
    try:
        assert wait_for(lambda: service.snapshot().state == ERROR)
        assert service.snapshot().error
        assert service.snapshot().lost_for_s is None
    finally:
        service.close()


def test_the_firmwares_503_text_is_the_reason(server, make_service):
    camera = server()
    camera.stream_override = (503, "text/plain", b"camera init failed: 0x105")
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().state == ERROR)
    assert service.snapshot().error == "camera init failed: 0x105"


def test_a_host_that_is_not_a_camera_is_refused(server, make_service):
    camera = server()
    camera.stream_override = (200, "text/html", b"<html>router</html>")
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().state == ERROR)
    assert "not a video stream" in service.snapshot().error


def test_setting_the_same_target_twice_opens_one_stream(server, make_service):
    camera = server(fps=20)
    service = make_service(camera)
    for _ in range(3):
        service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().state == LIVE)
    time.sleep(0.2)
    assert camera.streams == 1


def test_stopping_goes_off_and_returns_quickly_even_while_reading(server, make_service):
    camera = server(fps=1)  # the reader is blocked waiting for the next frame
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().state == LIVE)
    began = time.monotonic()
    service.set_target(None)
    assert time.monotonic() - began < 0.5
    snapshot = service.snapshot()
    assert snapshot.state == OFF and snapshot.jpeg is None and snapshot.frame == 0


def test_status_is_read_once_the_stream_is_live(server, make_service):
    camera = server()
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().settings.get("framesize") == 10)
    assert dict(service.snapshot().settings)["quality"] == 12


def test_a_control_is_sent_and_status_read_again(server, make_service):
    camera = server()
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().settings.get("framesize") == 10)
    service.set_control("framesize", 11)
    assert wait_for(lambda: service.snapshot().settings.get("framesize") == 11)
    assert camera.controls == [("framesize", 11)]


def test_the_newest_value_of_a_control_wins_when_several_are_queued(server, make_service):
    camera = server()
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().settings)
    began = time.monotonic()
    for value in range(5):
        service.set_control("brightness", value)
    assert time.monotonic() - began < 0.1            # the caller never waits for the network
    assert wait_for(lambda: service.snapshot().settings.get("brightness") == 4)
    assert camera.controls[-1] == ("brightness", 4)


def test_a_refused_control_is_reported_and_clears_with_the_next_good_one(server, make_service):
    camera = server()
    camera.control_codes["quality"] = 500
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().settings)
    service.set_control("quality", 99)
    assert wait_for(lambda: "quality" in service.snapshot().control_error)
    assert service.snapshot().settings["quality"] == 12   # unchanged on the camera
    service.set_control("brightness", 1)
    assert wait_for(lambda: service.snapshot().control_error == "")


def test_a_control_while_off_does_nothing(server, make_service):
    camera = server()
    service = make_service(camera)
    service.set_control("brightness", 1)
    time.sleep(0.1)
    assert camera.controls == []


def test_a_status_error_from_the_firmware_is_shown(server, make_service):
    camera = server(status={"error": "camera init failed", "sensor": "none"})
    service = make_service(camera)
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.snapshot().control_error != "")
    assert "camera init failed" in service.snapshot().control_error


def test_latest_bgr_decodes_once_per_frame_and_is_read_only(server, make_service):
    camera = server(fps=100)
    service = make_service(camera)
    assert service.latest_bgr() is None
    service.set_target("127.0.0.1")
    assert wait_for(lambda: service.latest_bgr() is not None)
    image, counter = service.latest_bgr()
    assert image.shape == (120, 160, 3) and not image.flags.writeable
    assert round(float(image.mean())) in [frame_number(f) for f in FRAMES]
    again = service.latest_bgr()
    assert again[1] != counter or again[0] is image   # one decode per frame


def test_recording_writes_video_and_frame_times_that_a_reader_can_use(server, make_service, tmp_path):
    camera = server(frames=[encode_jpeg(road_scene(320, 240, p)) for p in (0, 3, 6)], fps=40)
    service = make_service(camera)
    stem = tmp_path / "run_20261207_120000"
    service.set_target("127.0.0.1")
    service.set_recording(stem)
    assert wait_for(lambda: service.snapshot().frame >= 12)
    assert service.snapshot().recording
    service.set_recording(None)
    assert not service.snapshot().recording
    assert video_path(stem).is_file()
    with frames_path(stem).open() as file:
        rows = list(csv.reader(file))
    assert rows[0] == ["time"] and len(rows) > 10
    from datetime import datetime
    started = datetime.fromisoformat(rows[1][0])
    reader = FrameReader.open(stem, started)
    try:
        shown = reader.at(0.05)
        assert shown.state == "replay" and shown.jpeg and (shown.width, shown.height) == (320, 240)
    finally:
        reader.close()


def test_the_same_recording_stem_again_keeps_one_recording(server, make_service, tmp_path):
    camera = server(fps=40)
    service = make_service(camera)
    stem = tmp_path / "run_a"
    service.set_target("127.0.0.1")
    service.set_recording(stem)
    assert wait_for(lambda: service.snapshot().frame >= 3)
    service.set_recording(stem)       # would fail with FileExistsError inside a new recorder
    time.sleep(0.1)
    assert service.snapshot().record_error == ""
    service.set_recording(None)


def test_a_photo_is_the_current_jpeg_under_a_timestamp(tmp_path):
    from datetime import datetime
    path = save_photo(FRAMES[1], tmp_path / "photos", now=lambda: datetime(2026, 12, 7, 9, 8, 7, 123000))
    assert path.name == "20261207_090807_123.jpg" and path.read_bytes() == FRAMES[1]
    with pytest.raises(FileExistsError):
        save_photo(FRAMES[0], tmp_path / "photos", now=lambda: datetime(2026, 12, 7, 9, 8, 7, 123000))
