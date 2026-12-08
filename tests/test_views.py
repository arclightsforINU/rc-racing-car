from types import SimpleNamespace

import pytest

from carlink import views
from carlink.alerts import Event, Level
from carlink.car_rules import GEAR_SHARE_PCT, RUN_STOP_S
from carlink.car_state import Gear, HeadlightMode, Limit, Status
from carlink.trip import TripSummary
from helpers import make_state


class FakeFrame:
    def __init__(self, state=None, live=True, hint=""):
        self.state, self.live, self.hint, self.cue = state, live, hint, None


class FakeLink:
    def __init__(self, running=True, no_response=False, rx_hz=20.0):
        self.running, self.no_response, self.rx_hz = running, no_response, rx_hz


def test_a_silent_car_has_no_values_that_could_be_read_as_measurements():
    car = views.car_map(FakeFrame())
    assert car["present"] is False
    assert all(car[key] is None for key in ("capPct", "speedCmS", "frontCm", "rearCm", "batteryMv", "seq"))
    assert car["gear"] == "" and car["remainingS"] == RUN_STOP_S


def test_car_map_names_gear_limit_lamps_and_the_stage_1_zero_speed():
    state = make_state(gear=Gear.R, status=Status.IGNITION | Status.REVERSE_LIGHT, rear_cm=40,
                       run_time_s=590, speed_cm_s=0, limit=Limit.REAR_STOP, headlight_mode=HeadlightMode.AUTO)
    car = views.car_map(FakeFrame(state))
    assert (car["gear"], car["capPct"], car["limit"], car["headlightMode"]) == (
        "R", GEAR_SHARE_PCT[Gear.R], "rear_stop", "auto")
    assert car["reverse"] and car["ignition"] and not car["brake"]
    assert car["speedCmS"] is None and car["remainingS"] == 10 and car["rearCm"] == 40


def test_the_cap_is_the_gears_share_of_the_max_output_the_car_reports():
    lowered = views.car_map(FakeFrame(make_state(gear=Gear.SECOND, max_output_pct=60, limit=Limit.POT)))
    assert (lowered["capPct"], lowered["maxOutputPct"]) == (42, 60)                 # 71 % of 60
    unreported = views.car_map(FakeFrame(make_state(gear=Gear.SECOND)))
    assert (unreported["capPct"], unreported["maxOutputPct"]) == (GEAR_SHARE_PCT[Gear.SECOND], None)


def test_the_gauge_spans_what_the_car_can_reach_at_the_max_output():
    def gauge(**state):
        return views.car_map(FakeFrame(make_state(**state)))["gaugeRangePct"]
    assert gauge(max_output_pct=60) == [-36, 60]          # reverse gets 60 % of the max output
    assert gauge() == [-60, 100] == views.car_map(FakeFrame(None))["gaugeRangePct"]
    assert gauge(max_output_pct=0) == [-6, 10]            # never narrower than 10 forward


def test_link_quality_follows_the_status_rate_and_is_zero_while_silent():
    frame = FakeFrame()
    for link, quality in ((FakeLink(rx_hz=20.0), 100), (FakeLink(rx_hz=10.0), 50), (FakeLink(rx_hz=30.0), 100),
                          (FakeLink(no_response=True), 0), (FakeLink(running=False), 0)):
        frame.link = link
        assert views.link_quality(frame) == quality


def test_a_measured_zero_speed_is_a_measurement_only_when_the_sensor_is_fitted():
    assert views.car_map(FakeFrame(make_state(speed_cm_s=0, has_wheel_speed=True)))["speedCmS"] == 0
    assert views.car_map(FakeFrame(make_state(speed_cm_s=0)))["speedCmS"] is None
    assert views.car_map(FakeFrame(make_state(speed_cm_s=42, has_wheel_speed=True)))["speedCmS"] == 42


def link_view(**fields):
    values = dict(running=True, connected=True, no_response=False, wheel_lost=False, error="", device="COM5",
                  interval_s=0.02, tx_hz=50.0, rx_hz=20.0, tx_frames=1, rx_frames=1, seq_gaps=0, rejected_frames=0,
                  tx_bytes=14, rx_bytes=24, controls=(0x8000, 0, 0, 0, 0xFFFF), state=None, received_at=None,
                  now=10.0, console=(), car_restarts=2, sketch_version="2026.12.07.1")
    return SimpleNamespace(**{**values, **fields})


@pytest.mark.parametrize("fault, port_fault, car_fault", [("", "", ""),
                                                         ("port_gone.bluetooth", "port_gone.bluetooth", ""),
                                                         ("port_busy", "port_busy", ""),
                                                         ("noise.arduino", "", "noise.arduino"),
                                                         ("signal_lost.bluetooth", "", "signal_lost.bluetooth")])
def test_the_link_map_names_the_fault_by_where_it_is(fault, port_fault, car_fault):
    frame = FakeFrame()
    frame.link, frame.fault, frame.port_kind = link_view(), fault, "bluetooth"
    link = views.link_map(frame, None, "", 100.0)
    assert (link["portFault"], link["carFault"]) == (port_fault, car_fault)
    assert (link["portKind"], link["carRestarts"], link["sketchVersion"], link["baud"]) == (
        "bluetooth", 2, "2026.12.07.1", 115200)


def test_history_is_newest_first_and_trip_gears_use_their_names():
    events = [Event(1.0, "wheel_lost", Level.WARNING, True), Event(2.0, "wheel_lost", Level.WARNING, False)]
    assert [e["raised"] for e in views.history_list(events)] == [False, True]
    trip = TripSummary(12.0, 8.0, 30, 10, 3, {Gear.FIRST: 5.0, Gear.R: 2.0}, 1, 22)
    assert views.trip_map(trip)["gearS"] == {"1": 5.0, "R": 2.0}
    assert views.trip_map(None) is None


def test_console_lines_carry_the_local_time_they_arrived():
    import time
    frame = FakeFrame()
    frame.link = SimpleNamespace(now=50.0, console=((48.0, "reset: power-on"), (50.0, "lcd: 0x27")))
    wall = time.mktime((2026, 12, 7, 20, 0, 10, 0, 0, -1))
    assert views.console_list(frame, wall) == [{"at": "20:00:08", "text": "reset: power-on"},
                                               {"at": "20:00:10", "text": "lcd: 0x27"}]


def test_car_map_says_which_stage_2_parts_are_fitted():
    car = views.car_map(FakeFrame(make_state(has_front_sonar=True)))
    assert car["hasFrontSonar"] is True and car["hasWheelSpeed"] is False
    assert views.car_map(FakeFrame())["hasFrontSonar"] is False


def test_the_lcd_greeting_text_follows_the_last_cue_while_the_car_shows_it():
    from carlink.car_state import FACE_GREETING
    from carlink.protocol import Cue
    frame = FakeFrame(make_state(face=FACE_GREETING))
    frame.cue = (Cue.WELCOME, "MINJI")
    assert [line.strip() for line in views.car_map(frame)["lcdText"]] == ["WELCOME", "MINJI"]
    frame.state = make_state(face=6)
    assert views.car_map(frame)["lcdText"] == []
