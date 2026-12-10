import pytest

from carlink.speed_watch import NOISE_AFTER_S, STUCK_AFTER_S, STUCK_MIN_OUTPUT_PCT, SpeedWatch
from helpers import make_state


def sensor_state(**fields):
    return make_state(has_wheel_speed=True, **fields)


def test_output_without_any_speed_for_seconds_is_a_stuck_wheel():
    watch = SpeedWatch()
    state = sensor_state(output=30, speed_cm_s=0)
    assert watch.update(state, 0.0) == ""
    assert watch.update(state, STUCK_AFTER_S - 0.1) == ""
    assert watch.update(state, STUCK_AFTER_S) == "speed_stuck"


def test_reverse_output_counts_too_and_a_small_output_does_not():
    watch = SpeedWatch()
    assert watch.update(sensor_state(output=-STUCK_MIN_OUTPUT_PCT, speed_cm_s=0), 0.0) == ""
    assert watch.update(sensor_state(output=-STUCK_MIN_OUTPUT_PCT, speed_cm_s=0), STUCK_AFTER_S) == "speed_stuck"
    quiet = SpeedWatch()
    quiet.update(sensor_state(output=STUCK_MIN_OUTPUT_PCT - 1, speed_cm_s=0), 0.0)
    assert quiet.update(sensor_state(output=STUCK_MIN_OUTPUT_PCT - 1, speed_cm_s=0), 60.0) == ""


def test_a_speed_with_no_output_for_seconds_is_noise():
    watch = SpeedWatch()
    state = sensor_state(output=0, speed_cm_s=12)
    watch.update(state, 0.0)
    assert watch.update(state, NOISE_AFTER_S - 0.1) == ""
    assert watch.update(state, NOISE_AFTER_S) == "speed_noise"


def test_a_good_reading_restarts_the_wait():
    watch = SpeedWatch()
    watch.update(sensor_state(output=30, speed_cm_s=0), 0.0)
    watch.update(sensor_state(output=30, speed_cm_s=20), 2.0)
    assert watch.update(sensor_state(output=30, speed_cm_s=0), STUCK_AFTER_S + 1.0) == ""


@pytest.mark.parametrize("state", [None, make_state(output=30, speed_cm_s=0)])
def test_no_sensor_no_verdict(state):
    watch = SpeedWatch()
    watch.update(state, 0.0)
    assert watch.update(state, 100.0) == ""
