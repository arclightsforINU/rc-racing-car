import random

import pytest

from camera_helpers import encode_jpeg, frame_number, numbered_jpeg, part
from carcam.mjpeg import MAX_FRAME_BYTES, MjpegParser, jpeg_size

JPEGS = [numbered_jpeg(n) for n in (10, 90, 170, 250)]


def feed_in_pieces(stream: bytes, size: int):
    parser = MjpegParser()
    frames = []
    for start in range(0, len(stream), size):
        frames += parser.feed(stream[start:start + size])
    return frames


@pytest.mark.parametrize("size", [1, 2, 7, 100, 4096, 10**6])
@pytest.mark.parametrize("with_length", [True, False])
def test_frames_come_out_whole_however_the_bytes_are_split(size, with_length):
    stream = b"".join(part(jpeg, with_length) for jpeg in JPEGS)
    assert feed_in_pieces(stream, size) == JPEGS


def test_first_part_may_start_without_its_boundary():
    stream = JPEGS[0] + part(JPEGS[1])
    assert feed_in_pieces(stream, 33) == JPEGS[:2]


def test_garbage_between_parts_is_dropped():
    stream = b"junk\r\n" + part(JPEGS[0]) + b"\x00\xff\x01 more junk" + part(JPEGS[1], with_length=False) + b"tail"
    assert feed_in_pieces(stream, 50) == JPEGS[:2]


def test_pure_garbage_yields_nothing_and_does_not_grow_without_bound():
    parser = MjpegParser()
    rng = random.Random(1)
    for _ in range(200):
        assert parser.feed(bytes(rng.randrange(0, 0xD0) for _ in range(4096))) == []
    assert len(parser._buffer) <= 16 * 1024


def test_a_length_that_is_too_short_loses_only_that_frame():
    short = part(JPEGS[0]).replace(f"Content-Length: {len(JPEGS[0])}".encode(), b"Content-Length: 40")
    assert feed_in_pieces(short + part(JPEGS[1]) + part(JPEGS[2]), 128) == JPEGS[1:3]


def test_a_length_that_covers_no_jpeg_is_skipped():
    not_jpeg = b"\xff\xd8" + b"\x00" * 50  # starts like an image and never ends
    stream = b"--b\r\nContent-Length: 52\r\n\r\n" + not_jpeg + part(JPEGS[1])
    assert feed_in_pieces(stream, 64) == [JPEGS[1]]


def test_padding_after_the_end_marker_is_trimmed_when_a_length_is_given():
    padded = JPEGS[0] + b"\x00\x00\x00"
    header = f"\r\n--b\r\nContent-Length: {len(padded)}\r\n\r\n".encode()
    assert feed_in_pieces(header + padded, 20) == [JPEGS[0]]


def test_an_image_that_never_ends_is_given_up():
    parser = MjpegParser()
    parser.feed(b"\xff\xd8")
    parser.feed(b"\x11" * (MAX_FRAME_BYTES + 10))
    assert parser._buffer == b""
    assert parser.feed(part(JPEGS[0])) == [JPEGS[0]]


def test_frames_decode_to_what_was_sent():
    stream = part(JPEGS[1]) + part(JPEGS[3])
    assert [frame_number(f) for f in feed_in_pieces(stream, 77)] == [90, 250]


def test_jpeg_size_reads_the_frame_header_without_decoding():
    import numpy as np
    assert jpeg_size(encode_jpeg(np.zeros((48, 64, 3), np.uint8))) == (64, 48)
    assert jpeg_size(b"\xff\xd8\xff\xd9") is None
    assert jpeg_size(b"") is None
