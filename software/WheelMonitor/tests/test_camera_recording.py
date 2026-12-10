import csv
from datetime import datetime, timedelta

import pytest

from camera_helpers import frame_number, numbered_jpeg
from carcam import FrameReader, Recorder, frames_path, video_path
from carcam.replay import MAX_GAP_S
from carcam.snapshot import NO_VIDEO, REPLAY

START = datetime(2026, 12, 7, 14, 30, 0)


def record(stem, offsets, numbers=None, size=(160, 120)):
    recorder = Recorder(stem)
    for index, offset in enumerate(offsets):
        number = numbers[index] if numbers else 20 + 40 * index
        recorder.add(numbered_jpeg(number, *size), START + timedelta(seconds=offset))
    recorder.close()
    return recorder


def shown_number(snapshot):
    return frame_number(snapshot.jpeg)


@pytest.fixture
def stem(tmp_path):
    return tmp_path / "run_20261207_143000"


def test_frames_csv_lists_each_frame_time_in_the_run_logs_format(stem):
    record(stem, [0.0, 0.5, 1.25])
    with frames_path(stem).open() as file:
        rows = list(csv.reader(file))
    assert rows == [["time"], ["2026-12-07T14:30:00.000"], ["2026-12-07T14:30:00.500"], ["2026-12-07T14:30:01.250"]]
    assert video_path(stem).stat().st_size > 0


def test_a_recording_without_frames_leaves_no_files(stem):
    record(stem, [])
    assert not video_path(stem).exists() and not frames_path(stem).exists()


def test_a_frame_that_does_not_decode_is_skipped_not_listed(stem):
    recorder = Recorder(stem)
    recorder.add(numbered_jpeg(60), START)
    recorder.add(b"\xff\xd8 not an image \xff\xd9", START + timedelta(seconds=1))
    recorder.add(numbered_jpeg(180), START + timedelta(seconds=2))
    recorder.close()
    with frames_path(stem).open() as file:
        assert len(list(csv.reader(file))) == 3  # header and two frames
    reader = FrameReader.open(stem, START)
    assert shown_number(reader.at(2.0)) in range(170, 190)
    reader.close()


def test_the_reader_returns_the_last_frame_at_or_before_a_position(stem):
    record(stem, [0.0, 1.0, 2.0, 3.0], numbers=[20, 90, 160, 230])
    reader = FrameReader.open(stem, START)
    try:
        for position, expected in [(0.0, 20), (0.99, 20), (1.0, 90), (1.7, 90), (2.4, 160), (3.0, 230), (3.9, 230)]:
            snapshot = reader.at(position)
            assert snapshot.state == REPLAY
            assert abs(shown_number(snapshot) - expected) <= 6, position
    finally:
        reader.close()


def test_seeking_backwards_and_jumping_around_finds_the_right_frame(stem):
    record(stem, [i * 0.5 for i in range(12)], numbers=[10 + 20 * i for i in range(12)])
    reader = FrameReader.open(stem, START)
    try:
        for index in (0, 1, 2, 3, 10, 4, 5, 11, 0, 6):
            assert abs(shown_number(reader.at(index * 0.5)) - (10 + 20 * index)) <= 6, index
    finally:
        reader.close()


def test_the_same_frame_is_one_object_until_the_position_moves_on(stem):
    record(stem, [0.0, 1.0])
    reader = FrameReader.open(stem, START)
    try:
        first = reader.at(0.2)
        assert reader.at(0.4).jpeg is first.jpeg
        assert reader.at(1.1).jpeg is not first.jpeg
    finally:
        reader.close()


def test_positions_far_from_every_frame_have_no_video(stem):
    record(stem, [5.0, 5.5])
    reader = FrameReader.open(stem, START)
    try:
        assert reader.at(0.0).state == NO_VIDEO                    # before the camera was running
        assert reader.at(5.2).state == REPLAY
        assert reader.at(5.5 + MAX_GAP_S + 0.1).state == NO_VIDEO  # after it was lost
        assert reader.at(5.5 + MAX_GAP_S - 0.1).state == REPLAY
    finally:
        reader.close()


def test_frame_times_are_taken_from_the_run_start_not_the_first_frame(stem):
    record(stem, [3.0, 3.5])
    reader = FrameReader.open(stem, START - timedelta(seconds=1))   # the run began 1 s earlier
    try:
        assert reader.at(4.0).state == REPLAY and reader.at(0.0).state == NO_VIDEO
    finally:
        reader.close()


def test_a_frame_of_another_size_is_scaled_to_the_first(stem):
    recorder = Recorder(stem)
    recorder.add(numbered_jpeg(50, 160, 120), START)
    recorder.add(numbered_jpeg(150, 320, 240), START + timedelta(seconds=1))
    recorder.close()
    reader = FrameReader.open(stem, START)
    try:
        assert (reader.at(1.0).width, reader.at(1.0).height) == (160, 120)
    finally:
        reader.close()


def test_a_run_without_video_or_with_broken_files_has_no_reader(stem):
    assert FrameReader.open(stem, START) is None
    video_path(stem).write_bytes(b"not a video")
    frames_path(stem).write_text("time\n2026-12-07T14:30:00.000\n")
    assert FrameReader.open(stem, START) is None
    frames_path(stem).write_text("when\nx\n")
    assert FrameReader.open(stem, START) is None


def test_an_unwritable_place_is_reported_and_add_never_raises(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    recorder = Recorder(blocker / "run")       # a folder cannot be made under a file
    for _ in range(3):
        recorder.add(numbered_jpeg(10), START)
    recorder.close()
    assert recorder.error
