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


class Limit(IntEnum):
    """What holds the car's output cap at its current value (detail byte, bits 0-3).
    When several limits give the same cap the car reports the first in this order."""
    NOT_REPORTED = 0   # a sketch older than the detail byte
    LINK_LOST = 1
    ARMING = 2         # ESC arming: neutral for 3 s after power-up
    IGNITION_OFF = 3
    TIME_STOP = 4
    PARK = 5
    REAR_STOP = 6
    THROTTLE_HELD = 7  # the accelerator must be released once after the link or ignition came up
    POT = 8            # gear cap scaled down by the potentiometer
    GEAR = 9           # gear cap, potentiometer fully up
    FRONT_OBSTACLE = 10  # stage 2: the front distance, 250 cm down to 0 at 100 cm
    FRONT_FAULT = 11     # stage 2: the front sonar is not answering, first gear's cap at most


class HeadlightMode(IntEnum):
    """Mode chosen with button 3 (detail byte, bits 4-5)."""
    NOT_REPORTED = 0
    OFF = 1
    ON = 2
    AUTO = 3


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


FACE_GREETING = 7   # the face byte while the LCD shows a cue's message


@dataclass(frozen=True)
class CarState:
    """Wire sentinels are already mapped to None (distance 65535, battery 0)."""
    seq: int
    gear: Gear
    status: Status
    wiper: int
    output: int
    steering: int
    face: int                  # the LCD face rule's priority number 1..6, or FACE_GREETING
    speed_cm_s: int
    front_cm: Optional[int]
    rear_cm: Optional[int]
    battery_mv: Optional[int]
    run_time_s: int
    limit: Limit = Limit.NOT_REPORTED
    headlight_mode: HeadlightMode = HeadlightMode.NOT_REPORTED
    has_front_sonar: bool = False   # stage 2 parts, as the sketch's HAS_ flags say
    has_wheel_speed: bool = False
    # The max output the car's potentiometer sets, percent of the full ESC range; None from a sketch that
    # does not report it and in a recorded run (car_rules.output_cap_pct then takes it as 100).
    max_output_pct: Optional[int] = None
    raw: bytes = field(default=b"", repr=False, compare=False)
