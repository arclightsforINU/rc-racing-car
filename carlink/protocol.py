"""Serial frames between the laptop and the car (the car sketch uses the same table).

PC -> car, 14 bytes every 20 ms, unchanged from the original WheelMonitor:
    AA 55 | steering u16 | brake u16 | accel u16 | buttons u16 | dpad u16 | 55 AA
car -> PC, 24 bytes every 50 ms:
    A5 5A | seq | gear | status u16 | wiper | output i8 | steering i8 | face |
    speed u16 | front u16 | rear u16 | battery u16 | spare | run time u16 |
    xor(bytes 2..20) | 5A A5
All multi-byte fields are little-endian.
"""
from __future__ import annotations

import struct
from functools import reduce
from operator import xor
from typing import List, Optional, Sequence

from .car_state import CarState, Gear, Status

CONTROL_START = b"\xAA\x55"
CONTROL_END = b"\x55\xAA"
STATUS_START = b"\xA5\x5A"
STATUS_END = b"\x5A\xA5"

STATUS_FRAME_SIZE = 24
CHECKED_RANGE = slice(2, 21)
CHECKSUM_INDEX = 21

# Steering centre, brake and accel released, no buttons, dpad centred.
NEUTRAL_CONTROLS = (0x8000, 0, 0, 0, 0xFFFF)
ACCEL_FIELD = 2

NO_DISTANCE = 0xFFFF
NO_BATTERY = 0

_CONTROL_FIELD_COUNT = 5
_STATUS_STRUCT = struct.Struct("<2sBBHBbbBHHHHBHB2s")
assert _STATUS_STRUCT.size == STATUS_FRAME_SIZE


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


def checksum(frame: bytes) -> int:
    return reduce(xor, frame[CHECKED_RANGE], 0)


def _none_if(value: int, sentinel: int) -> Optional[int]:
    return None if value == sentinel else value


def decode_status(frame: bytes) -> CarState:
    if len(frame) != STATUS_FRAME_SIZE:
        raise FrameError(f"status frame must be {STATUS_FRAME_SIZE} bytes, got {len(frame)}")
    (start, seq, gear, status, wiper, output, steering, face, speed, front, rear,
     battery, _spare, run_time, check, end) = _STATUS_STRUCT.unpack(frame)
    if start != STATUS_START or end != STATUS_END:
        raise FrameError("bad start or end marker")
    if check != checksum(frame):
        raise FrameError("bad checksum")
    try:
        gear = Gear(gear)
    except ValueError:
        raise FrameError(f"unknown gear {gear}") from None
    return CarState(
        seq=seq,
        gear=gear,
        status=Status(status),
        wiper=wiper,
        output=output,
        steering=steering,
        face=face,
        speed_cm_s=speed,
        front_cm=_none_if(front, NO_DISTANCE),
        rear_cm=_none_if(rear, NO_DISTANCE),
        battery_mv=_none_if(battery, NO_BATTERY),
        run_time_s=run_time,
        raw=bytes(frame),
    )


class StatusFrameParser:
    """Splits a byte stream into status frames.

    Resynchronises on the start bytes, drops anything that is not a valid frame
    (including the old 14-byte echoes) and keeps partial frames for the next feed.
    """

    def __init__(self) -> None:
        self._buffer = bytearray()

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
                del buffer[:len(buffer) - keep]
                return None
            del buffer[:start]
            if len(buffer) < STATUS_FRAME_SIZE:
                return None
            try:
                state = decode_status(bytes(buffer[:STATUS_FRAME_SIZE]))
            except FrameError:
                del buffer[0]
                continue
            del buffer[:STATUS_FRAME_SIZE]
            return state
