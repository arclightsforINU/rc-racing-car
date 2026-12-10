"""Trip statistics folded from timed car states: the live trip card and the run list use the same fold."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence

from .car_state import CarState, Gear, Status

# Status bits counted as warnings in a trip summary (each rise counts once).
WARNING_BITS = (Status.SIGNAL_LOST | Status.EMERGENCY_BRAKE | Status.BATTERY_WARNING | Status.BATTERY_STOP
                | Status.TIME_WARNING | Status.TIME_STOP | Status.SENSOR_FAULT)
# A gap longer than this between two samples (link silence) is not counted as time in a gear.
MAX_STEP_S = 0.5


@dataclass(frozen=True)
class TripSummary:
    duration_s: float           # time with the ignition on
    moving_s: float             # time with non-zero output
    max_forward_pct: int
    max_reverse_pct: int
    shifts: int
    gear_s: Dict[Gear, float]
    warnings: int
    min_rear_cm: Optional[int]
    # Stage 2 only: None unless the car reported a wheel speed sensor during the trip.
    distance_cm: Optional[float] = None
    max_speed_cm_s: Optional[int] = None

    @property
    def avg_speed_cm_s(self) -> Optional[float]:
        """Distance over ignition-on time, as a car's trip computer averages."""
        if self.distance_cm is None or self.duration_s <= 0:
            return None
        return self.distance_cm / self.duration_s


@dataclass
class TripStats:
    _last_t: Optional[float] = None
    _last: Optional[CarState] = None
    duration_s: float = 0.0
    moving_s: float = 0.0
    max_forward_pct: int = 0
    max_reverse_pct: int = 0
    shifts: int = 0
    gear_s: Dict[Gear, float] = field(default_factory=lambda: {gear: 0.0 for gear in Gear})
    warnings: int = 0
    min_rear_cm: Optional[int] = None
    distance_cm: Optional[float] = None
    max_speed_cm_s: Optional[int] = None

    def add(self, t: float, state: CarState) -> None:
        last, last_t = self._last, self._last_t
        if last is not None and last_t is not None:
            step = t - last_t
            if 0 < step <= MAX_STEP_S and Status.IGNITION in last.status:
                self.duration_s += step
                self.gear_s[last.gear] += step
                if last.output != 0:
                    self.moving_s += step
                if last.has_wheel_speed:
                    self.distance_cm = (self.distance_cm or 0.0) + last.speed_cm_s * step
            if state.gear != last.gear:
                self.shifts += 1
            self.warnings += bin(int(state.status & ~last.status & WARNING_BITS)).count("1")
        self.max_forward_pct = max(self.max_forward_pct, state.output)
        self.max_reverse_pct = max(self.max_reverse_pct, -state.output)
        if state.has_wheel_speed:
            self.max_speed_cm_s = max(self.max_speed_cm_s or 0, state.speed_cm_s)
        if state.rear_cm is not None:
            self.min_rear_cm = state.rear_cm if self.min_rear_cm is None else min(self.min_rear_cm, state.rear_cm)
        self._last, self._last_t = state, t

    def summary(self) -> TripSummary:
        return TripSummary(self.duration_s, self.moving_s, self.max_forward_pct, self.max_reverse_pct,
                           self.shifts, dict(self.gear_s), self.warnings, self.min_rear_cm, self.distance_cm,
                           self.max_speed_cm_s)


def summarize(samples: Sequence) -> TripSummary:
    """samples: anything with .t and .state (carlink.replay.Sample)."""
    stats = TripStats()
    for sample in samples:
        stats.add(sample.t, sample.state)
    return stats.summary()
