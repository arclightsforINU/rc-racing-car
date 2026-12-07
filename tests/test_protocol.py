import pytest

from carlink.car_state import Gear, Status
from carlink.protocol import (FrameError, StatusFrameParser, checksum, decode_status,
                              encode_control)
from helpers import status_frame


def test_encode_control_matches_original_layout():
    frame = encode_control((32768, 100, 65535, 0x1FFF, 0xFFFF))
    assert frame == bytes.fromhex("AA55 0080 6400 FFFF FF1F FFFF 55AA")
    assert len(frame) == 14


def test_encode_control_clamps_out_of_range_values():
    frame = encode_control((-5, 70000, 0, 0, 0))
    assert frame[2:6] == bytes.fromhex("0000 FFFF")


def test_encode_control_rejects_wrong_field_count():
    with pytest.raises(ValueError):
        encode_control((1, 2, 3))


def test_decode_status_fields():
    frame = status_frame(seq=7, gear=0, status=0x0081, wiper=2, output=-30, steering=-100,
                         face=4, speed=120, front=250, rear=42, battery=7400, run_time=125)
    state = decode_status(frame)
    assert (state.seq, state.gear, state.wiper, state.output, state.steering, state.face) == (
        7, Gear.R, 2, -30, -100, 4)
    assert state.status == Status.IGNITION | Status.REVERSE_LIGHT
    assert (state.speed_cm_s, state.front_cm, state.rear_cm, state.battery_mv, state.run_time_s) == (
        120, 250, 42, 7400, 125)
    assert state.raw == frame


def test_stage1_sentinels_become_none():
    state = decode_status(status_frame(front=0xFFFF, rear=0xFFFF, battery=0, speed=0))
    assert state.front_cm is None and state.rear_cm is None and state.battery_mv is None
    assert state.speed_cm_s == 0


@pytest.mark.parametrize("bit", range(16))
def test_each_status_bit_maps_to_its_flag(bit):
    state = decode_status(status_frame(status=1 << bit))
    assert int(state.status) == 1 << bit
    assert len(list(flag for flag in Status if flag in state.status)) == 1


def test_checksum_is_xor_of_bytes_2_to_20():
    frame = status_frame(seq=3, gear=2, run_time=0x0102)
    expected = 0
    for byte in frame[2:21]:
        expected ^= byte
    assert frame[21] == expected == checksum(frame)


def test_decode_rejects_bad_checksum():
    frame = bytearray(status_frame())
    frame[10] ^= 0x01
    with pytest.raises(FrameError):
        decode_status(bytes(frame))


@pytest.mark.parametrize("mutate", [
    lambda f: f[:-1],
    lambda f: b"\x00" + f[1:],
    lambda f: f[:-1] + b"\x00",
])
def test_decode_rejects_bad_length_or_markers(mutate):
    with pytest.raises(FrameError):
        decode_status(mutate(status_frame()))


def test_decode_rejects_unknown_gear():
    with pytest.raises(FrameError):
        decode_status(status_frame(gear=9))


def test_parser_returns_frames_in_order():
    parser = StatusFrameParser()
    data = status_frame(seq=1) + status_frame(seq=2) + status_frame(seq=3)
    assert [s.seq for s in parser.feed(data)] == [1, 2, 3]


def test_parser_handles_partial_frames_byte_by_byte():
    parser = StatusFrameParser()
    states = []
    for byte in status_frame(seq=9) + status_frame(seq=10):
        states += parser.feed(bytes([byte]))
    assert [s.seq for s in states] == [9, 10]


def test_parser_resyncs_after_garbage():
    parser = StatusFrameParser()
    garbage = b"\x00\x11\xA5\xA5\x5A\x42" + b"\xFF" * 7
    states = parser.feed(garbage + status_frame(seq=5) + b"\x99" + status_frame(seq=6))
    assert [s.seq for s in states] == [5, 6]


def test_parser_discards_corrupt_frame_and_keeps_next():
    bad = bytearray(status_frame(seq=1))
    bad[15] ^= 0xFF
    parser = StatusFrameParser()
    states = parser.feed(bytes(bad) + status_frame(seq=2))
    assert [s.seq for s in states] == [2]


def test_parser_discards_old_14_byte_echoes():
    parser = StatusFrameParser()
    echo = encode_control((0x5AA5, 0xA55A, 0, 0, 0xFFFF))
    states = parser.feed(echo * 3 + status_frame(seq=4) + echo)
    assert [s.seq for s in states] == [4]


def test_parser_keeps_lone_start_byte_across_feeds():
    parser = StatusFrameParser()
    frame = status_frame(seq=8)
    assert parser.feed(b"\x00\x00" + frame[:1]) == []
    assert [s.seq for s in parser.feed(frame[1:])] == [8]


def test_parser_buffer_does_not_grow_on_endless_garbage():
    parser = StatusFrameParser()
    for _ in range(1000):
        parser.feed(b"\x01\x02\x03\x04")
    assert len(parser._buffer) <= 1
