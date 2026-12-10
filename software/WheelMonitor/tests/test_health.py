from types import SimpleNamespace

import pytest

from carcam.snapshot import CameraSnapshot, ERROR, LIVE
from carlink import health
from carlink.car_state import Gear, Limit, Status
from carlink.protocol import EXPECTED_SKETCH_VERSION
from carlink.settings import Settings
from helpers import make_state


def facts(state=None, console=(), live=True, camera=None, settings=None, fault="", speed_fault="",
          face=(True, ""), webcam_error="", log_name="run_1.csv", **link):
    link_view = SimpleNamespace(**{"running": True, "connected": True, "no_response": state is None, "rx_hz": 20.0,
                                   "error": "", "device": "COM5", "rx_frames": 0 if state is None else 50,
                                   "car_restarts": 0, "sketch_version": EXPECTED_SKETCH_VERSION, "now": 100.0,
                                   "first_frame_at": None if state is None else 90.0, **link})
    frame = SimpleNamespace(state=state, live=live, reading=object(), link=link_view, camera=camera or CameraSnapshot(),
                            fault=fault, speed_fault=speed_fault, port_kind="arduino")
    wheel = SimpleNamespace(problem=lambda: "", device=SimpleNamespace(name="T98"))
    return health.Facts(frame, wheel, settings or Settings(), face, "", "", log_name, health.Console(console),
                        webcam_error)


def car(**fields):
    """A current sketch's state: it reports what limits the output."""
    return make_state(**{"limit": Limit.PARK, **fields})


def rows(f):
    return {check.key: (check.state, check.reason, check.text) for check in health.run_checks(f)}


def test_stage_1_car_shows_stage_2_parts_as_not_fitted_not_as_faults():
    got = rows(facts(car(rear_cm=42), ["lcd: 0x27", "rear sonar: ok"]))
    assert got["car"] == ("ok", "car_ok", EXPECTED_SKETCH_VERSION)
    assert got["lcd"] == ("ok", "lcd_ok", "0x27")
    assert got["rear_sonar"] == ("ok", "sonar_ok", "42 cm")
    assert got["front_sonar"] == ("off", "front_not_fitted", "")
    assert got["wheel_speed"] == ("off", "speed_not_fitted", "")


def test_stage_2_parts_report_their_readings():
    state = car(front_cm=55, speed_cm_s=30, has_front_sonar=True, has_wheel_speed=True)
    got = rows(facts(state))
    assert got["front_sonar"] == ("ok", "sonar_ok", "55 cm")
    assert got["wheel_speed"] == ("ok", "speed_ok", "30 cm/s")


def test_the_newest_console_line_about_a_part_wins():
    state = car(status=Status.SENSOR_FAULT, has_front_sonar=True)
    got = rows(facts(state, ["rear sonar: ok", "front sonar: ok", "front sonar: no echo"]))
    assert got["front_sonar"][:2] == ("fail", "sonar_no_echo")
    assert got["rear_sonar"][:2] == ("ok", "sonar_ok")


def test_a_no_echo_seen_earlier_in_the_connection_does_not_vanish_when_the_line_says_ok_again():
    state = car(has_front_sonar=True)
    got = rows(facts(state, ["front sonar: no echo", "front sonar: ok"]))
    assert got["front_sonar"][:2] == ("warn", "sonar_fault_seen")


@pytest.mark.parametrize("gear, failing, fine", [(Gear.R, "rear_sonar", "front_sonar"),
                                                 (Gear.SECOND, "front_sonar", "rear_sonar")])
def test_the_fault_bit_belongs_to_the_sonar_of_the_gear_and_outranks_a_damaged_console_line(gear, failing, fine):
    state = car(gear=gear, status=Status.SENSOR_FAULT, has_front_sonar=True)
    # The "no echo" line was torn on the radio link: the newest line the program saw says "ok".
    got = rows(facts(state, ["rear sonar: ok", "front sonar: ok"]))
    assert got[failing][:2] == ("fail", "sonar_no_echo")
    assert got[fine][:2] == ("ok", "sonar_ok")


def test_the_fault_bit_in_p_blames_no_sonar():
    got = rows(facts(car(gear=Gear.P, status=Status.SENSOR_FAULT, has_front_sonar=True)))
    assert got["rear_sonar"][1] == got["front_sonar"][1] == "sonar_ok"


@pytest.mark.parametrize("line, reason", [("reset: brown-out", "reset_brown_out"),
                                          ("reset: watchdog", "reset_watchdog")])
def test_an_unexpected_restart_is_reported_on_the_car_row(line, reason):
    assert rows(facts(car(), [line]))["car"][:2] == ("warn", reason)


def test_a_restart_the_link_saw_is_counted_on_the_car_row():
    assert rows(facts(car(), ["reset: unknown"], car_restarts=2))["car"] == ("warn", "car_restarted", "2x")


def test_the_sketch_version_is_checked_against_the_one_the_program_was_built_for():
    assert rows(facts(car(), sketch_version="2020.01.01"))["car"] == (
        "warn", "sketch_mismatch", f"2020.01.01 != {EXPECTED_SKETCH_VERSION}")
    assert rows(facts(car()))["car"][:2] == ("ok", "car_ok")


def test_a_car_that_never_prints_its_banner_is_named_after_a_few_seconds():
    silent = dict(sketch_version="", first_frame_at=100.0)
    assert rows(facts(car(), **{**silent, "now": 100.0 + health.BANNER_WAIT_S}))["car"][:2] == ("ok", "car_ok")
    assert rows(facts(car(), **{**silent, "now": 100.1 + health.BANNER_WAIT_S}))["car"][:2] == ("warn", "no_banner")


def test_an_old_sketch_is_named():
    assert rows(facts(make_state(limit=Limit.NOT_REPORTED)))["car"][:2] == ("warn", "old_sketch")


@pytest.mark.parametrize("line, expected", [
    ("lcd: none (no I2C device)", ("warn", "lcd_missing", "")),
    ("lcd: none (0x20 answers)", ("warn", "lcd_other_address", "0x20")),
    ("lcd: i2c timeout, off", ("warn", "lcd_timeout", "")),
    ("lcd: 0x27 no answer", ("fail", "lcd_no_answer", "0x27")),
    ("lcd: 0x3F", ("ok", "lcd_ok", "0x3F")),
])
def test_the_lcd_states_are_named(line, expected):
    assert rows(facts(car(), [line]))["lcd"] == expected


def test_the_lcd_row_recovers_when_the_car_says_the_address_answers_again():
    assert rows(facts(car(), ["lcd: 0x27 no answer", "lcd: 0x27"]))["lcd"] == ("ok", "lcd_ok", "0x27")


@pytest.mark.parametrize("millivolts, expected", [(4870, ("ok", "supply_ok", "4.87 V")),
                                                  (4500, ("ok", "supply_ok", "4.50 V")),   # a healthy 5 V rail reads this low
                                                  (4275, ("ok", "supply_ok", "4.28 V")),
                                                  (4274, ("warn", "supply_weak", "4.27 V")),
                                                  (4050, ("warn", "supply_weak", "4.05 V")),
                                                  (4049, ("fail", "supply_low", "4.05 V"))])
def test_the_logic_supply_limits_allow_for_the_bandgap_reference_tolerance(millivolts, expected):
    assert (health.SUPPLY_OK_MV, health.SUPPLY_FAIL_MV) == (4275, 4050)
    assert rows(facts(car(), [f"vcc: {millivolts} mV"]))["supply"] == expected


def test_the_logic_supply_is_not_reported_by_an_older_sketch_and_not_checked_without_a_car():
    assert rows(facts(car()))["supply"] == ("off", "supply_unknown", "")
    assert rows(facts(None))["supply"] == ("off", "no_car", "")


def test_a_silent_car_leaves_car_parts_unchecked_and_fails_the_link():
    got = rows(facts(None, fault="no_response.arduino"))
    assert got["link"][:2] == ("fail", "no_response.arduino")
    assert {got[k][:2] for k in ("car", "supply", "lcd", "rear_sonar", "front_sonar", "wheel_speed")} == {("off", "no_car")}
    assert rows(facts(car(), live=False))["car"][:2] == ("off", "no_car")


def test_each_port_fault_fails_the_port_row_and_leaves_the_link_row_unchecked():
    for key in ("port_gone.bluetooth", "port_busy", "port_error.arduino"):
        got = rows(facts(None, fault=key, connected=False, error="boom"))
        assert got["port"] == ("fail", key, "boom") and got["link"][:2] == ("off", "no_port")


def test_a_failed_first_connect_stays_in_the_port_row():
    got = rows(facts(None, fault="port_busy", running=False, connected=False, error="busy"))
    assert got["port"] == ("fail", "port_busy", "busy") and got["link"][:2] == ("off", "not_connected")


def test_status_frames_without_controls_reaching_the_car_fail_the_link_row():
    got = rows(facts(car(status=Status.SIGNAL_LOST), fault="signal_lost.bluetooth"))
    assert got["link"][:2] == ("fail", "signal_lost.bluetooth")


def test_a_weak_link_is_a_warning():
    assert rows(facts(car(), rx_hz=9.0))["link"] == ("warn", "weak_link", "9 Hz")


@pytest.mark.parametrize("fault", ["speed_stuck", "speed_noise"])
def test_a_wheel_speed_that_cannot_be_right_is_not_ok(fault):
    state = car(has_wheel_speed=True, speed_cm_s=0)
    assert rows(facts(state, speed_fault=fault))["wheel_speed"] == ("warn", fault, "0 cm/s")


def test_the_run_log_row_says_what_the_log_is_really_doing():
    assert rows(facts(None, log_name=""))["log"][:2] == ("off", "not_connected")
    assert rows(facts(None))["log"][:2] == ("off", "log_waiting")          # connected, no frame yet
    assert rows(facts(car()))["log"][:2] == ("ok", "log_ok")
    assert rows(facts(car(), no_response=True))["log"] == ("warn", "log_stopped", "run_1.csv")


def test_the_face_row_names_a_webcam_that_would_not_open():
    assert rows(facts(car(), face=(False, "models missing")))["face"] == ("warn", "face_unavailable", "models missing")
    assert rows(facts(car(), webcam_error="camera busy"))["face"] == ("warn", "face_webcam", "camera busy")
    assert rows(facts(car()))["face"][:2] == ("ok", "face_ok")


def test_the_camera_row_follows_the_setting_and_the_stream():
    on = Settings(camera=True)
    assert rows(facts(car()))["camera"][:2] == ("off", "camera_off")
    assert rows(facts(car(), camera=CameraSnapshot(state=LIVE, fps=12.4), settings=on))["camera"] == (
        "ok", "camera_live", "12 fps")
    assert rows(facts(car(), camera=CameraSnapshot(state=ERROR, error="timed out"), settings=on))[
        "camera"] == ("fail", "camera_error", "timed out")
