"""Serial frames between the laptop and the car (the car sketch uses the same table).

PC -> car, 14 bytes every 20 ms, unchanged from the original WheelMonitor:
    AA 55 | steering u16 | brake u16 | accel u16 | buttons u16 | dpad u16 | 55 AA
PC -> car on a session event, 14 bytes, sent three times after consecutive control frames:
    AA 56 | seq << 4 | cue | name: 8 x ASCII 0x20-0x7E, 0-padded | xor(bytes 2..10) | 55 AA
    The car plays the cue's buzzer melody and shows its LCD greeting with the name when seq (0-15)
    differs from the last one it accepted (it forgets that after boot and after a link drop).
    Sketches without cues ignore AA 56.
PC -> car for the circuit check, 14 bytes on every link tick while a check runs (the car follows the
    latest one for its link timeout):
    AA 57 | part | level 0..100 | 7 zero bytes | xor(bytes 2..10) | 55 AA
    Sketches without the check ignore AA 57.
car -> PC, 24 bytes every 50 ms:
    A5 5A | seq | gear | status u16 | wiper and cap | output i8 | steering i8 | face |
    speed u16 | front u16 | rear u16 | battery u16 | detail | run time u16 |
    xor(bytes 2..20) | 5A A5
car -> PC between frames: console lines "#" text "\r\n", printable ASCII, at most 61 bytes with the
    line end. A state report comes at boot and whenever the control link comes up, then a line when
    a reported state changes:
    #RC-CAR <version> front=<0|1> speed=<0|1>
    #reset: <power-on|external|brown-out|watchdog|unknown>
    #lcd: <0x27|0x3F>                  backpack in use
    #lcd: <0x27|0x3F> no answer        unplugged or without power since boot; the line without
                                       "no answer" follows when it answers again
    #lcd: none (<0x20> answers)        no listed address answered at boot, another device did
                                       (hex without padding, e.g. 0x8; the lowest one)
    #lcd: none (no I2C device)         nothing answered on the bus
    #lcd: i2c timeout, off
    #rear sonar: <ok|no echo>
    #front sonar: <ok|no echo>         only with a front sonar fitted
    #vcc: <mV> mV                      logic supply (internal reference, +-10 %), in the report and
                                       then every 5 s
    Circuit check, not part of the report:
    #test: on <part> <level>           part is the TestPart number; when the part or level changes
    #test: refused <ignition|gear|link>  once per run of refused test frames
    #test: off                         no test frame for the link timeout, or a condition failed
    #sense: pot=<0-1023> light=<0-1023> rear=<cm|-> front=<cm|-|x> pulses=<n|x>
                                       every 200 ms while on; - no echo, x not fitted; pulses since
                                       the check began
All multi-byte fields are little-endian. detail: bits 0-3 Limit, bits 4-5 HeadlightMode,
bit 6 front sonar fitted, bit 7 wheel speed sensor fitted (stage 2 parts); a sketch without the
detail byte sends 0, read as "not reported" and "not fitted".
"""
from __future__ import annotations

import re
import struct
from enum import IntEnum
from functools import reduce
from operator import xor
from typing import List, Optional, Sequence

from .car_rules import MAX_OUTPUT_STEP_PCT
from .car_state import CarState, Gear, HeadlightMode, Limit, Status

CONTROL_START = b"\xAA\x55"
CONTROL_END = b"\x55\xAA"
CUE_START = b"\xAA\x56"
TEST_START = b"\xAA\x57"
STATUS_START = b"\xA5\x5A"
STATUS_END = b"\x5A\xA5"

# Must equal SERIAL_BAUD and SKETCH_VERSION in rc_car/settings.h; tests/test_protocol.py compares them.
SERIAL_BAUD = 115200
EXPECTED_SKETCH_VERSION = "2026.12.08.2"

STATUS_FRAME_SIZE = 24
CHECKED_RANGE = slice(2, 21)
CHECKSUM_INDEX = 21

# Steering centre, brake and accel released, no buttons, dpad centred.
NEUTRAL_CONTROLS = (0x8000, 0, 0, 0, 0xFFFF)
ACCEL_FIELD = 2
BUTTONS_FIELD = 3
DPAD_FIELD = 4

NO_DISTANCE = 0xFFFF
NO_BATTERY = 0

_CONTROL_FIELD_COUNT = 5
_STATUS_STRUCT = struct.Struct("<2sBBHBbbBHHHHBHB2s")
assert _STATUS_STRUCT.size == STATUS_FRAME_SIZE


class Cue(IntEnum):
    """Buzzer melodies the car plays on request (enum Cue in rc_car/car_types.h)."""
    WELCOME = 1   # a driver signed in
    DENIED = 2    # a sign-in failed, or the person may not drive (guest)
    LOCKED = 3    # too many wrong PINs
    GOODBYE = 4   # signed out
    GREET = 5     # a registered person was recognised in front of the car's camera


class TestPart(IntEnum):
    """What the circuit check commands (enum TestPart in rc_car/car_types.h)."""
    __test__ = False   # not a pytest class

    NONE = 0           # test mode with every output at rest: the sensor readout only
    HEADLIGHT = 1
    TAIL = 2
    TURN_LEFT = 3
    TURN_RIGHT = 4
    REVERSE_LIGHT = 5
    BUZZER = 6
    STEER = 7          # level 0 left, 50 centre, 100 right
    WIPER = 8
    ESC = 9            # level = forward percent, the car clamps it
    LCD = 10


TEST_LEVEL_MAX = 100
TEST_FILLER_BYTES = 7
CUE_NAME_BYTES = 8
DETAIL_FRONT_SONAR = 0x40
DETAIL_WHEEL_SPEED = 0x80
# Byte 6: the wiper in bits 0-1, the max output in MAX_OUTPUT_STEP_PCT steps + 1 in bits 2-7 (0 = not reported).
WIPER_MASK = 0x03
WIPER_MAX_OUTPUT_SHIFT = 2


class FrameError(ValueError):
    """A byte string that is not a valid status frame."""


def _clamp_u16(value: int) -> int:
    return max(0, min(0xFFFF, int(value)))


def encode_control(values: Sequence[int]) -> bytes:
    """values: steering, brake, accel, buttons, dpad (each clamped to u16)."""
    if len(values) != _CONTROL_FIELD_COUNT:
        raise ValueError(f"expected {_CONTROL_FIELD_COUNT} control values, got {len(values)}")
    payload = struct.pack("<5H", *map(_clamp_u16, values))
    return CONTROL_START + payload + CONTROL_END


def encode_cue(cue: Cue, seq: int, name: str = "") -> bytes:
    """name: what the LCD shows (see lcd_text.lcd_name); refuses anything but up to 8 printable
    ASCII characters (ValueError), since the car rejects the whole frame for one bad byte."""
    raw = name.encode("ascii")
    if len(raw) > CUE_NAME_BYTES or any(not 0x20 <= b <= 0x7E for b in raw):
        raise ValueError(f"cue name must be up to {CUE_NAME_BYTES} printable ASCII characters: {name!r}")
    body = bytes(((seq & 0x0F) << 4 | Cue(cue),)) + raw.ljust(CUE_NAME_BYTES, b"\0")
    return CUE_START + body + bytes((reduce(xor, body, 0),)) + CONTROL_END


def encode_test(part: TestPart, level: int = 0) -> bytes:
    """The circuit check's command for one part; the car ignores a frame whose level is above 100."""
    if not 0 <= level <= TEST_LEVEL_MAX:
        raise ValueError(f"test level must be 0..{TEST_LEVEL_MAX}: {level}")
    body = bytes((TestPart(part), level)) + bytes(TEST_FILLER_BYTES)
    return TEST_START + body + bytes((reduce(xor, body, 0),)) + CONTROL_END


def checksum(frame: bytes) -> int:
    return reduce(xor, frame[CHECKED_RANGE], 0)


def _none_if(value: int, sentinel: int) -> Optional[int]:
    return None if value == sentinel else value


def _max_output(steps_plus_one: int) -> Optional[int]:
    return (steps_plus_one - 1) * MAX_OUTPUT_STEP_PCT if steps_plus_one else None


def decode_status(frame: bytes) -> CarState:
    if len(frame) != STATUS_FRAME_SIZE:
        raise FrameError(f"status frame must be {STATUS_FRAME_SIZE} bytes, got {len(frame)}")
    (start, seq, gear, status, wiper, output, steering, face, speed, front, rear,
     battery, detail, run_time, check, end) = _STATUS_STRUCT.unpack(frame)
    if start != STATUS_START or end != STATUS_END:
        raise FrameError("bad start or end marker")
    if check != checksum(frame):
        raise FrameError("bad checksum")
    try:
        gear = Gear(gear)
        limit = Limit(detail & 0x0F)
        headlight_mode = HeadlightMode((detail >> 4) & 0x03)
    except ValueError:
        raise FrameError(f"unknown gear {gear} or detail 0x{detail:02X}") from None
    return CarState(
        seq=seq,
        gear=gear,
        status=Status(status),
        wiper=wiper & WIPER_MASK,
        output=output,
        steering=steering,
        face=face,
        speed_cm_s=speed,
        front_cm=_none_if(front, NO_DISTANCE),
        rear_cm=_none_if(rear, NO_DISTANCE),
        battery_mv=_none_if(battery, NO_BATTERY),
        run_time_s=run_time,
        limit=limit,
        headlight_mode=headlight_mode,
        has_front_sonar=bool(detail & DETAIL_FRONT_SONAR),
        has_wheel_speed=bool(detail & DETAIL_WHEEL_SPEED),
        max_output_pct=_max_output(wiper >> WIPER_MAX_OUTPUT_SHIFT),
        raw=bytes(frame),
    )


BENCH_LINE = re.compile(r"(?:test|sense): .*")   # the circuit check's lines; carlink.circuit reads them
BANNER_LINE = re.compile(r"RC-CAR (\S+)(?: .*)?")   # the car's first console line; group 1 = sketch version
CONSOLE_LINE = re.compile(rb"#([\x20-\x7E]*)\r?\n")
CONSOLE_TAIL_BYTES = 256   # an unterminated line longer than this is noise, not console text


class StatusFrameParser:
    """Splits a byte stream into status frames and console lines.

    Resynchronises on the start bytes, drops anything that is not a valid frame
    (including the old 14-byte echoes) and keeps partial frames for the next feed. Bytes
    between frames are searched for console lines, collected in `lines` until taken.
    """

    def __init__(self) -> None:
        self._buffer = bytearray()
        self._between = bytearray()
        self.lines: List[str] = []
        # Candidates that started with the start bytes but failed the checks (noise, a torn
        # frame, or start bytes that happened to occur inside another frame).
        self.rejected = 0

    def take_lines(self) -> List[str]:
        lines, self.lines = self.lines, []
        return lines

    def _skip(self, count: int) -> None:
        between = self._between
        between.extend(self._buffer[:count])
        del self._buffer[:count]
        end = 0
        for match in CONSOLE_LINE.finditer(between):
            self.lines.append(match.group(1).decode("ascii").strip())
            end = match.end()
        newline = between.rfind(b"\n")
        del between[:max(end, newline + 1, len(between) - CONSOLE_TAIL_BYTES)]

    def feed(self, data: bytes) -> List[CarState]:
        self._buffer.extend(data)
        states: List[CarState] = []
        while True:
            state = self._next()
            if state is None:
                return states
            states.append(state)

    def _next(self) -> Optional[CarState]:
        buffer = self._buffer
        while True:
            start = buffer.find(STATUS_START)
            if start < 0:
                # A lone first start byte may be completed by the next read.
                keep = 1 if buffer[-1:] == STATUS_START[:1] else 0
                self._skip(len(buffer) - keep)
                return None
            self._skip(start)
            if len(buffer) < STATUS_FRAME_SIZE:
                return None
            try:
                state = decode_status(bytes(buffer[:STATUS_FRAME_SIZE]))
            except FrameError:
                self.rejected += 1
                del buffer[0]
                continue
            del buffer[:STATUS_FRAME_SIZE]
            return state
