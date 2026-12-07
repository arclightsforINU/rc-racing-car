"""One decoded car -> PC status frame. Dashboard, sound and logger read only this."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum, IntFlag
from typing import Optional


class Gear(IntEnum):
    R = 0
    P = 1
    FIRST = 2
    SECOND = 3
    THIRD = 4


class Status(IntFlag):
    """Status bits, bit 0 first, in the order of the wire format."""
    IGNITION = 1 << 0
    BRAKE_LIGHT = 1 << 1
    HEADLIGHT = 1 << 2
    HIGH_BEAM = 1 << 3
    LEFT = 1 << 4
    RIGHT = 1 << 5
    HAZARD = 1 << 6
    REVERSE_LIGHT = 1 << 7
    SIGNAL_LOST = 1 << 8
    EMERGENCY_BRAKE = 1 << 9
    SCHOOL_ZONE = 1 << 10
    BATTERY_WARNING = 1 << 11
    BATTERY_STOP = 1 << 12
    TIME_WARNING = 1 << 13
    TIME_STOP = 1 << 14
    SENSOR_FAULT = 1 << 15


@dataclass(frozen=True)
class CarState:
    """Wire sentinels are already mapped to None (distance 65535, battery 0)."""
    seq: int
    gear: Gear
    status: Status
    wiper: int
    output: int
    steering: int
    face: int
    speed_cm_s: int
    front_cm: Optional[int]
    rear_cm: Optional[int]
    battery_mv: Optional[int]
    run_time_s: int
    raw: bytes = field(default=b"", repr=False, compare=False)
