import pytest

from carlink import dashboard
from carlink.car_state import Gear, Status
from carlink.link import LinkSnapshot
from carlink.protocol import encode_control
from helpers import make_state


def snapshot(state=None, running=True, connected=True, no_response=False, error="", tx=0, rx=0,
             controls=(0x8000, 0, 0, 0, 0xFFFF), wheel_lost=False):
    return LinkSnapshot(
        now=10.0, running=running, connected=connected, error=error, device="COM3", baud=115200,
        interval_s=0.02, state=state, received_at=9.9 if state else None, no_response=no_response,
        tx_bytes=tx, rx_bytes=rx, controls=controls, wheel_lost=wheel_lost)


def fields(view):
    return {f.key: f.text for f in (view.hero, *view.tiles)}


def lamps(view):
    return {lamp.label: lamp for row in view.lamp_rows for lamp in row}


def test_stage1_values_show_a_dash_not_zero():
    view = dashboard.build_view(snapshot(make_state(gear=Gear.P)), "en")
    texts = fields(view)
    assert texts["speed"] == texts["front"] == texts["battery"] == "-"
    assert texts["gear"] == "P"
    assert view.hero.key == "speed"


def test_measured_values_are_formatted_with_units():
    state = make_state(gear=Gear.SECOND, speed_cm_s=85, front_cm=240, rear_cm=33, battery_mv=7412,
                       run_time_s=125)
    texts = fields(dashboard.build_view(snapshot(state), "en"))
    assert texts == {"gear": "2", "speed": "85 cm/s", "battery": "7.41 V", "front": "240 cm",
                     "rear": "33 cm", "run_time": "2:05"}


@pytest.mark.parametrize("gear,text", [(Gear.R, "R"), (Gear.P, "P"), (Gear.FIRST, "1"),
                                       (Gear.SECOND, "2"), (Gear.THIRD, "3")])
def test_gear_text(gear, text):
    assert fields(dashboard.build_view(snapshot(make_state(gear=gear)), "en"))["gear"] == text


def test_reverse_gear_makes_the_rear_distance_the_hero():
    view = dashboard.build_view(snapshot(make_state(gear=Gear.R, rear_cm=42, speed_cm_s=10)), "en")
    assert (view.hero.key, view.hero.text) == ("rear", "42 cm")
    assert "rear" not in [f.key for f in view.tiles] and "speed" in [f.key for f in view.tiles]
    assert len(view.tiles) == 5


def test_reverse_without_rear_distance_shows_a_dash_hero():
    view = dashboard.build_view(snapshot(make_state(gear=Gear.R, rear_cm=None)), "en")
    assert (view.hero.key, view.hero.text) == ("rear", "-")


def test_lamps_follow_status_bits():
    state = make_state(status=Status.IGNITION | Status.LEFT | Status.BATTERY_STOP)
    shown = lamps(dashboard.build_view(snapshot(state), "en"))
    on = {label for label, lamp in shown.items() if lamp.on}
    assert on == {"Ignition", "Left", "Battery stop"}
    assert shown["Battery stop"].color == dashboard.LEVEL_COLORS["alert"]
    assert shown["Right"].color == dashboard.LAMP_OFF_COLOR


def test_there_is_a_lamp_for_every_status_bit_once():
    bits = [bit for row in dashboard.LAMP_ROWS for bit, _, _ in row]
    assert sorted(int(b) for b in bits) == sorted(int(b) for b in Status)


def test_no_response_blanks_values_and_lamps_and_shows_the_banner():
    state = make_state(status=Status.IGNITION, speed_cm_s=50, battery_mv=7000)
    view = dashboard.build_view(snapshot(state, no_response=True), "ko")
    assert view.banner == "차 응답 없음"
    assert set(fields(view).values()) == {"-"}
    assert not any(lamp.on for lamp in lamps(view).values())


@pytest.mark.parametrize("kwargs,banner", [
    (dict(running=False, connected=False), "Not connected"),
    (dict(connected=False, error="x"), "Port error, reconnecting"),
    (dict(no_response=True), "No response from car"),
    (dict(wheel_lost=True), "Wheel lost"),
    (dict(wheel_lost=True, no_response=True), "No response from car"),
    (dict(), ""),
])
def test_banner_priority(kwargs, banner):
    assert dashboard.build_view(snapshot(**kwargs), "en").banner == banner


def test_notes_report_silent_audio_and_log_errors():
    view = dashboard.build_view(snapshot(), "en", audio_error="no device", log_error="disk full")
    assert view.notes == ("Sound off: no device", "Log error: disk full")
    assert dashboard.build_view(snapshot(), "en").notes == ()


def test_both_languages_define_the_same_strings():
    assert dashboard.STRINGS["ko"].keys() == dashboard.STRINGS["en"].keys()
    assert all(dashboard.STRINGS["ko"].values()) and all(dashboard.STRINGS["en"].values())


def test_views_compare_equal_when_nothing_changed():
    state = make_state(speed_cm_s=5)
    assert dashboard.build_view(snapshot(state), "en") == dashboard.build_view(snapshot(state), "en")
    assert dashboard.build_view(snapshot(state), "en") != dashboard.build_view(snapshot(state), "ko")


def test_view_switch_caption_names_the_other_view():
    assert "Dashboard" in dashboard.view_switch_caption(False, "en")
    assert "Wheel" in dashboard.view_switch_caption(True, "en")


def test_tx_text_shows_values_and_the_14_byte_frame():
    values = (32768, 100, 65535, 0b101, 0xFFFF)
    text = dashboard.tx_text(snapshot(tx=140, controls=values), "en")
    assert "Steering=32768" in text and "Buttons=0b0000000000101 (5)" in text
    assert "AA 55 | 00 80 64 00 FF FF 05 00 FF FF | 55 AA" in text and "total 140 bytes" in text
    assert encode_control(values).hex(" ").upper().startswith("AA 55 00 80")


def test_tx_text_before_anything_was_sent():
    assert dashboard.tx_text(snapshot(tx=0), "en") == "No data has been sent yet."


def test_rx_text():
    assert "Waiting" in dashboard.rx_text(snapshot(), "en")
    state = make_state(seq=9, gear=Gear.R)
    text = dashboard.rx_text(snapshot(state, rx=48), "en")
    assert "Seq=9" in text and "Gear=R" in text and "total 48 bytes" in text


def test_link_status_text():
    text, healthy = dashboard.link_status_text(snapshot(), "en")
    assert healthy and text == "Connected: COM3 @ 115200 baud / 20ms"
    text, healthy = dashboard.link_status_text(snapshot(connected=False, error="gone"), "en")
    assert not healthy and "gone" in text


def test_link_status_line_says_wheel_lost_in_both_languages():
    text, healthy = dashboard.link_status_text(snapshot(wheel_lost=True), "en")
    assert text.endswith("/ Wheel lost") and not healthy
    text, _ = dashboard.link_status_text(snapshot(wheel_lost=True), "ko")
    assert text.endswith("/ 핸들 없음")
    text, _ = dashboard.link_status_text(snapshot(connected=False, error="x", wheel_lost=True), "en")
    assert "Wheel lost" in text
