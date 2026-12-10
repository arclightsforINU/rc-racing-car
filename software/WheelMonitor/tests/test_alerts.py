import pytest

from carlink.alerts import ALERTS, CLEAR_HOLD_S, RESTART_ALERT_S, WARNING_REPEAT_S, AlertInput, AlertTracker, Level
from carlink.car_state import Gear, Status
from helpers import make_state

ON = Status.IGNITION


def data(state=None, **link):
    values = dict(live=True, running=True, wheel_lost=False)
    values.update(link)
    return AlertInput(state=state, **values)


def keys(update):
    return [a.key for a in update.active]


@pytest.fixture
def tracker():
    return AlertTracker()


def test_quiet_link_raises_nothing(tracker):
    update = tracker.update(data(make_state(status=ON)), 0.0, 1000.0)
    assert update.active == () and update.announce == ()


@pytest.mark.parametrize("link, key", [
    (dict(fault="port_gone.bluetooth"), "port_gone.bluetooth"),
    (dict(fault="port_busy"), "port_busy"),
    (dict(fault="no_response.arduino"), "no_response.arduino"),
    (dict(fault="noise.bluetooth"), "noise.bluetooth"),
    (dict(wheel_lost=True), "wheel_lost"),
])
def test_link_problems_are_warnings(tracker, link, key):
    update = tracker.update(data(**link), 0.0, 1000.0)
    assert keys(update) == [key] and update.announce == (Level.WARNING,)


def test_nothing_about_the_link_while_disconnected_or_replaying(tracker):
    assert tracker.update(data(running=False, fault="port_busy", wheel_lost=True), 0.0, 0.0).active == ()
    assert tracker.update(data(live=False, fault="no_response.arduino"), 0.0, 0.0).active == ()


def test_most_severe_first_and_one_sound_per_level(tracker):
    state = make_state(gear=Gear.FIRST, status=ON | Status.TIME_WARNING | Status.SENSOR_FAULT | Status.SIGNAL_LOST)
    update = tracker.update(data(state), 0.0, 0.0)
    assert keys(update) == ["signal_lost.other", "time_warning", "sensor_fault.front"]
    assert update.announce == (Level.WARNING, Level.CAUTION)


def test_time_stop_replaces_time_warning(tracker):
    update = tracker.update(data(make_state(status=ON | Status.TIME_WARNING | Status.TIME_STOP)), 0.0, 0.0)
    assert keys(update) == ["time_stop"]


@pytest.mark.parametrize("rear, expected", [(15, ["rear_stop"]), (16, []), (None, [])])
def test_rear_stop_follows_the_cars_15_cm_rule(tracker, rear, expected):
    state = make_state(gear=Gear.R, status=ON, rear_cm=rear)
    assert keys(tracker.update(data(state), 0.0, 0.0)) == expected


def test_rear_stop_needs_reverse_and_ignition(tracker):
    assert keys(tracker.update(data(make_state(gear=Gear.FIRST, status=ON, rear_cm=5)), 0.0, 0.0)) == []
    assert keys(tracker.update(data(make_state(gear=Gear.R, rear_cm=5)), 0.0, 0.0)) == []


def test_warning_repeats_until_dismissed_caution_does_not(tracker):
    state = make_state(gear=Gear.R, status=ON | Status.TIME_STOP | Status.SENSOR_FAULT)
    assert tracker.update(data(state), 0.0, 0.0).announce == (Level.WARNING, Level.CAUTION)
    assert tracker.update(data(state), WARNING_REPEAT_S - 0.1, 0.0).announce == ()
    assert tracker.update(data(state), WARNING_REPEAT_S, 0.0).announce == (Level.WARNING,)
    tracker.dismiss("time_stop")
    update = tracker.update(data(state), 3 * WARNING_REPEAT_S, 0.0)
    assert update.announce == () and update.active[0].dismissed


def test_clears_only_after_the_hold_and_records_history(tracker):
    tracker.update(data(fault="no_response.arduino"), 0.0, 100.0)
    assert keys(tracker.update(data(), 0.5, 100.5)) == ["no_response.arduino"]
    assert tracker.update(data(fault="no_response.arduino"), 0.8, 100.8).announce == ()  # flicker: not raised again
    assert keys(tracker.update(data(), 1.0, 101.0)) == ["no_response.arduino"]
    assert keys(tracker.update(data(), 1.0 + CLEAR_HOLD_S, 102.0)) == []
    assert [(e.key, e.raised, e.at) for e in tracker.history] == [("no_response.arduino", True, 100.0),
                                                                   ("no_response.arduino", False, 102.0)]


def test_dismissal_ends_with_the_alert(tracker):
    tracker.update(data(fault="no_response.arduino"), 0.0, 0.0)
    tracker.dismiss("no_response.arduino")
    tracker.update(data(), 0.0, 0.0)
    tracker.update(data(), CLEAR_HOLD_S, 0.0)
    update = tracker.update(data(fault="no_response.arduino"), 10.0, 0.0)
    assert not update.active[0].dismissed and update.announce == (Level.WARNING,)


def test_info_alerts_are_listed_but_silent(tracker):
    update = tracker.update(data(audio_error="no device"), 0.0, 0.0)
    assert keys(update) == ["audio_off"] and update.announce == ()


def test_every_alert_key_is_unique():
    names = [key for key, _, _ in ALERTS]
    assert len(names) == len(set(names))


@pytest.mark.parametrize("on, lost_s, live, expected", [
    (True, 2.5, True, ["camera_lost"]),
    (True, 2.0, True, []),          # the car's rule is "more than 2 s"
    (True, 0.4, True, []),          # a quick reconnect is not reported
    (True, None, True, []),         # never live, or live now
    (False, 30.0, True, []),        # the camera setting is off
    (True, 30.0, False, []),        # replaying a run
])
def test_camera_lost_needs_the_setting_and_a_once_live_stream_lost_for_over_two_seconds(tracker, on, lost_s, live, expected):
    assert keys(tracker.update(data(live=live, camera_on=on, camera_lost_s=lost_s), 0.0, 0.0)) == expected


def test_camera_lost_is_a_caution_with_a_sound_and_clears_after_the_hold(tracker):
    update = tracker.update(data(camera_on=True, camera_lost_s=3.0), 0.0, 0.0)
    assert update.active[0].level == Level.CAUTION and update.announce == (Level.CAUTION,)
    tracker.update(data(camera_on=True, camera_lost_s=None), 1.0, 1.0)
    assert keys(tracker.update(data(camera_on=True, camera_lost_s=None), 1.0 + CLEAR_HOLD_S, 2.0)) == []


@pytest.mark.parametrize("gear, sonar_bit, expected", [
    (Gear.R, True, ["sensor_fault.rear"]),
    (Gear.FIRST, True, ["sensor_fault.front"]),
    (Gear.THIRD, True, ["sensor_fault.front"]),
    (Gear.P, True, []),             # P measures no sonar, so the bit cannot be about one
    (Gear.R, False, []),
])
def test_the_sensor_fault_names_the_sonar_of_the_current_gear(tracker, gear, sonar_bit, expected):
    state = make_state(gear=gear, status=ON | (Status.SENSOR_FAULT if sonar_bit else Status(0)))
    assert keys(tracker.update(data(state), 0.0, 0.0)) == expected


@pytest.mark.parametrize("kind", ["arduino", "bluetooth", "other"])
def test_the_lost_controls_alert_is_worded_for_the_port_kind(tracker, kind):
    state = make_state(status=Status.SIGNAL_LOST)
    assert keys(tracker.update(data(state, port_kind=kind), 0.0, 0.0)) == [f"signal_lost.{kind}"]


@pytest.mark.parametrize("age, expected", [(0.0, ["car_restarted"]), (RESTART_ALERT_S, ["car_restarted"]),
                                           (RESTART_ALERT_S + 0.1, []), (None, [])])
def test_a_car_restart_is_a_caution_for_a_while(tracker, age, expected):
    update = tracker.update(data(restart_age_s=age), 0.0, 0.0)
    assert keys(update) == expected
    assert update.announce == ((Level.CAUTION,) if expected else ())


@pytest.mark.parametrize("fault", ["speed_stuck", "speed_noise"])
def test_an_unbelievable_wheel_speed_is_a_caution(tracker, fault):
    update = tracker.update(data(speed_fault=fault), 0.0, 0.0)
    assert keys(update) == [fault] and update.active[0].level == Level.CAUTION


def test_raising_and_clearing_an_alert_is_written_to_the_program_log(tracker, caplog):
    caplog.set_level("INFO", logger="carlink.alerts")
    tracker.update(data(fault="port_busy"), 0.0, 0.0)
    tracker.update(data(), 1.0, 1.0)
    tracker.update(data(), 1.0 + CLEAR_HOLD_S, 2.0)
    assert [r.getMessage() for r in caplog.records] == ["alert raised: port_busy (warning)",
                                                        "alert cleared: port_busy"]
