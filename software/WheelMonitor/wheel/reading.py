"""One wheel reading in the convention of the control frame (carlink.protocol)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

FULL = 0xFFFF
CENTRE = 0x8000
CENTRED = 0xFFFF  # D-pad released
BUTTON_COUNT = 13
BUTTON_BITS = (1 << BUTTON_COUNT) - 1


@dataclass(frozen=True)
class WheelReading:
    """steering 0 = full left, 0x8000 = centre, 0xFFFF = full right.
    brake, accel 0 = released, 0xFFFF = fully pressed (the wheel reports them inverted).
    buttons: bit n-1 = button n. dpad: hundredths of a degree clockwise from up, CENTRED when released."""
    steering: int
    brake: int
    accel: int
    buttons: int
    dpad: int

    def controls(self) -> Tuple[int, int, int, int, int]:
        return (self.steering, self.brake, self.accel, self.buttons & BUTTON_BITS, self.dpad & 0xFFFF)


@dataclass(frozen=True)
class WheelDevice:
    """id is only meaningful to the backend that listed it; name is what the user picks."""
    id: int
    name: str
