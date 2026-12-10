"""Values from the car sketch (software/rc_car/settings.h in the RC car project) that the laptop
needs to explain what the car does. The car decides; these only describe its decisions.
tests/test_car_rules.py compares them with settings.h when the project folder is next to this one.
"""
from __future__ import annotations

from typing import Optional

from .car_state import CarState, Gear

# Percent of the full ESC range is what the battery and motor give. The car's potentiometer sets the max
# output from 0 to 100 % of it; each gear may use this share of the max output (GEAR_SHARE_*_PCT).
GEAR_SHARE_PCT = {Gear.R: 60, Gear.P: 0, Gear.FIRST: 50, Gear.SECOND: 71, Gear.THIRD: 100}
MAX_OUTPUT_STEP_PCT = 2  # MAX_OUTPUT_STEP_PCT: the max output moves, and is reported, in these steps
REAR_STOP_CM = 15        # REAR_STOP_CM: in R, this close or closer -> output cap 0
RUN_WARN_S = 8 * 60      # RUN_WARN_S
RUN_STOP_S = 10 * 60     # RUN_STOP_S: output cap 0 until the ignition is switched off and on
SHIFT_STOP_MS = 1500     # SHIFT_STOP_MS: neutral this long counts as stopped for P/R shifts
# Which sonar the car measures in each gear (SONAR_FOR_GEAR in rc_car.ino); P measures none. A sensor
# fault bit therefore speaks only for the sonar of the current gear.
SONAR_FOR_GEAR = {Gear.R: "rear", Gear.FIRST: "front", Gear.SECOND: "front", Gear.THIRD: "front"}


def max_output_pct(state: Optional[CarState]) -> int:
    """The max output the potentiometer sets, taken as 100 % where it is not reported or there is no car."""
    return 100 if state is None or state.max_output_pct is None else state.max_output_pct


def gear_cap_pct(gear: Gear, max_output: int) -> int:
    """The most the car puts out in this gear at this max output, percent of the full ESC range, as the car
    computes it (drive.cpp capGearAndPot)."""
    return GEAR_SHARE_PCT[gear] * max_output // 100


def output_cap_pct(state: CarState) -> int:
    return gear_cap_pct(state.gear, max_output_pct(state))
