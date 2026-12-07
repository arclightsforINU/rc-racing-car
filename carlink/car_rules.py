"""Values from the car sketch (software/rc_car/settings.h in the RC car project) that the laptop
needs to explain what the car does. The car decides; these only describe its decisions.
tests/test_car_rules.py compares them with settings.h when the project folder is next to this one.
"""
from __future__ import annotations

from .car_state import CarState, Gear

# Output cap per gear, percent of the full ESC range (GEAR_CAP_*_PCT).
GEAR_CAP_PCT = {Gear.R: 30, Gear.P: 0, Gear.FIRST: 25, Gear.SECOND: 35, Gear.THIRD: 50}
REAR_STOP_CM = 15        # REAR_STOP_CM: in R, this close or closer -> output cap 0
RUN_WARN_S = 8 * 60      # RUN_WARN_S
RUN_STOP_S = 10 * 60     # RUN_STOP_S: output cap 0 until the ignition is switched off and on
SHIFT_STOP_MS = 1500     # SHIFT_STOP_MS: neutral this long counts as stopped for P/R shifts
# Which sonar the car measures in each gear (SONAR_FOR_GEAR in rc_car.ino); P measures none. A sensor
# fault bit therefore speaks only for the sonar of the current gear.
SONAR_FOR_GEAR = {Gear.R: "rear", Gear.FIRST: "front", Gear.SECOND: "front", Gear.THIRD: "front"}


def output_cap_pct(state: CarState) -> int:
    """The most the car will put out in this gear: the gear's cap as the potentiometer scales it, as the
    car reports it, or the gear's cap where it is not reported."""
    return GEAR_CAP_PCT[state.gear] if state.gear_pot_cap_pct is None else state.gear_pot_cap_pct
