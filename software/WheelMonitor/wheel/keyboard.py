"""The keyboard as a racing wheel (demo build). The program says which controls are held; read()
turns them into a WheelReading like the wheel's own.

Steering and pedals travel at a fixed rate while held and come back when let go, so a tap gives a
little and a hold gives full travel, as in a driving game. A button or D-pad press shows for at least
TAP_S even when the key is let go sooner, as a quick press of a real button does: a tap can be shorter
than the program's poll, and the car reads control frames that reach it together as one, so a press in
a single frame can be lost.
"""
from __future__ import annotations

import time
from typing import Callable, Dict, List, Optional, Set

from .reading import CENTRE, CENTRED, FULL, WheelDevice, WheelReading

STEER_LEFT, STEER_RIGHT, ACCEL, BRAKE = "steer left", "steer right", "accel", "brake"
DPAD = {"dpad up": 0, "dpad right": 9000, "dpad down": 18000, "dpad left": 27000}

STEER_FULL_S = 0.6     # centre to full lock while held
STEER_RETURN_S = 0.3   # full lock back to centre when let go
PEDAL_FULL_S = 0.4
PEDAL_RELEASE_S = 0.15
TAP_S = 0.1            # a tapped button reads as pressed this long

NAME = "Keyboard"


def button(number: int) -> str:
    """The control name of wheel button `number` (1..13)."""
    return f"button {number}"


def _approach(value: float, target: float, seconds: float, dt: float) -> float:
    step = dt / seconds
    return min(target, value + step) if target > value else max(target, value - step)


class KeyboardBackend:
    label = "keyboard"

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._held: Set[str] = set()
        self._pressed_at: Dict[str, float] = {}
        self._at = clock()
        self._steer = 0.0          # -1 full left .. 1 full right
        self._pedals: Dict[str, float] = {ACCEL: 0.0, BRAKE: 0.0}

    def press(self, control: str) -> None:
        self._held.add(control)
        self._pressed_at[control] = self._clock()

    def release(self, control: str) -> None:
        self._held.discard(control)

    def devices(self) -> List[WheelDevice]:
        return [WheelDevice(0, NAME)]

    def read(self, device_id: int) -> Optional[WheelReading]:
        now = self._clock()
        dt, self._at = now - self._at, now
        target = (STEER_RIGHT in self._held) - (STEER_LEFT in self._held)
        self._steer = _approach(self._steer, target, STEER_FULL_S if target else STEER_RETURN_S, dt)
        for pedal in self._pedals:
            held = pedal in self._held
            self._pedals[pedal] = _approach(self._pedals[pedal], float(held), PEDAL_FULL_S if held else PEDAL_RELEASE_S, dt)
        down = self._held | {control for control, at in self._pressed_at.items() if now - at < TAP_S}
        buttons = sum(1 << (n - 1) for n in range(1, 14) if button(n) in down)
        dpad = next((angle for name, angle in DPAD.items() if name in down), CENTRED)
        return WheelReading(steering=round(CENTRE + self._steer * (FULL - CENTRE) if self._steer >= 0
                                           else CENTRE + self._steer * CENTRE),
                            brake=round(self._pedals[BRAKE] * FULL), accel=round(self._pedals[ACCEL] * FULL),
                            buttons=buttons, dpad=dpad)

    def problem(self) -> str:
        return ""

    def close(self) -> None:
        pass
