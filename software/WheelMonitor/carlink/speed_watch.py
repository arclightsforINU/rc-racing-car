"""Wheel speed readings that cannot be right for what the car is doing.

The car reports a measured speed of 0 and a speed it did not measure alike, so a dead sensor looks
like a parked car; the output the car is giving is the second opinion.
"""
from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

from .car_state import CarState

STUCK_MIN_OUTPUT_PCT = 10   # below this the motor may simply not overcome friction
STUCK_AFTER_S = 3.0
NOISE_AFTER_S = 5.0         # a rolling car coasts to a stop well within this

# reason, what must hold, for how long.
RULES: Tuple[Tuple[str, Callable[[CarState], bool], float], ...] = (
    ("speed_stuck", lambda s: abs(s.output) >= STUCK_MIN_OUTPUT_PCT and s.speed_cm_s == 0, STUCK_AFTER_S),
    ("speed_noise", lambda s: s.output == 0 and s.speed_cm_s > 0, NOISE_AFTER_S),
)


class SpeedWatch:
    def __init__(self) -> None:
        self._since: Dict[str, float] = {}

    def update(self, state: Optional[CarState], now: float) -> str:
        """The reason the speed reading is not believable, or "". state None or without a speed sensor: ""."""
        measured = state is not None and state.has_wheel_speed
        for reason, holds, after in RULES:
            if not (measured and holds(state)):
                self._since.pop(reason, None)
                continue
            if now - self._since.setdefault(reason, now) >= after:
                return reason
        return ""
