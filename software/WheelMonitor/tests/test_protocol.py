import re

import pytest

from carlink.car_state import Gear, Status
from carlink.protocol import (BANNER_LINE, EXPECTED_SKETCH_VERSION, SERIAL_BAUD, FrameError, StatusFrameParser,
                              checksum, decode_status, encode_control)
from helpers import needs_sketch, sketch_text, status_frame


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


def test_byte_6_carries_the_wiper_and_the_max_output_in_2_percent_steps_and_an_older_sketch_reports_none():
    state = decode_status(status_frame(wiper=1 | (30 + 1) << 2))
    assert (state.wiper, state.max_output_pct) == (1, 60)
    assert decode_status(status_frame(wiper=1 | 1 << 2)).max_output_pct == 0          # pot fully down
    assert decode_status(status_frame(wiper=1 | (50 + 1) << 2)).max_output_pct == 100
    older = decode_status(status_frame(wiper=2))
    assert (older.wiper, older.max_output_pct) == (2, None)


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


def test_detail_byte_carries_limit_and_headlight_mode():
    from carlink.car_state import HeadlightMode, Limit
    state = decode_status(status_frame(detail=0x38))  # reserved bits 6-7 clear, mode 3, limit 8
    assert (state.limit, state.headlight_mode) == (Limit.POT, HeadlightMode.AUTO)


def test_a_sketch_without_the_detail_byte_reads_as_not_reported():
    from carlink.car_state import HeadlightMode, Limit
    state = decode_status(status_frame())
    assert (state.limit, state.headlight_mode) == (Limit.NOT_REPORTED, HeadlightMode.NOT_REPORTED)


@pytest.mark.parametrize("code, name", [(0x0A, "FRONT_OBSTACLE"), (0x0B, "FRONT_FAULT")])
def test_the_front_sonar_limits_decode(code, name):
    from carlink.car_state import Limit
    assert decode_status(status_frame(detail=code)).limit is Limit[name]


def test_an_unknown_limit_is_a_bad_frame():
    with pytest.raises(FrameError):
        decode_status(status_frame(detail=0x0C))


def test_cue_frame_layout_matches_the_sketch():
    from carlink.protocol import NEUTRAL_CONTROLS, Cue, encode_control, encode_cue
    frame = encode_cue(Cue.GREET, 0x13, "MINJI")
    body = bytes([0x35]) + b"MINJI\0\0\0"
    check = 0
    for byte in body:
        check ^= byte
    assert frame == b"\xAA\x56" + body + bytes([check]) + b"\x55\xAA"
    assert len(frame) == len(encode_control(NEUTRAL_CONTROLS))


@pytest.mark.parametrize("name", ["NINECHARS", "J\u00f6", "TAB\t"])
def test_cue_names_the_lcd_cannot_show_are_refused(name):
    from carlink.protocol import Cue, encode_cue
    with pytest.raises(ValueError):
        encode_cue(Cue.WELCOME, 1, name)


def test_detail_bits_6_and_7_say_which_stage_2_parts_are_fitted():
    stage1 = decode_status(status_frame(detail=0x38))
    front_only = decode_status(status_frame(detail=0x78))
    both = decode_status(status_frame(detail=0xF8))
    assert (stage1.has_front_sonar, stage1.has_wheel_speed) == (False, False)
    assert (front_only.has_front_sonar, front_only.has_wheel_speed) == (True, False)
    assert (both.has_front_sonar, both.has_wheel_speed) == (True, True)
    assert both.limit == stage1.limit and both.headlight_mode == stage1.headlight_mode


def test_console_lines_between_frames_are_collected_and_frames_still_parse():
    parser = StatusFrameParser()
    stream = (b"# RC-CAR 2026.12.07 front=0 speed=0\r\n" + status_frame(seq=1) + b"# reset: brown-out\r"
              + b"\n" + b"\x00\x13garbage\n" + status_frame(seq=2) + b"#lcd: none")
    states = parser.feed(stream[:30]) + parser.feed(stream[30:])
    assert [s.seq for s in states] == [1, 2]
    assert parser.take_lines() == ["RC-CAR 2026.12.07 front=0 speed=0", "reset: brown-out"]
    parser.feed(b"\r\n")
    assert parser.take_lines() == ["lcd: none"]


def test_binary_noise_never_becomes_a_console_line_and_does_not_pile_up():
    parser = StatusFrameParser()
    parser.feed(bytes(range(256)) * 8 + b"\n")
    assert parser.take_lines() == []
    assert len(parser._between) <= 256


@needs_sketch
def test_the_sketch_version_and_baud_rate_are_the_ones_the_sketch_has():
    text = sketch_text("settings.h")
    assert EXPECTED_SKETCH_VERSION == re.search(r'SKETCH_VERSION\[\] PROGMEM = "([^"]+)"', text).group(1)
    assert SERIAL_BAUD == int(re.search(r"\bSERIAL_BAUD\s*=\s*(\d+)", text).group(1))


def test_the_banner_line_yields_the_sketch_version():
    assert BANNER_LINE.fullmatch("RC-CAR 2026.12.07.1 front=0 speed=0").group(1) == "2026.12.07.1"
    assert BANNER_LINE.fullmatch("reset: unknown") is None
