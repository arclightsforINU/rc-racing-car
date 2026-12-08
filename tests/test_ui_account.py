"""The sign-in, lock and profile screens in the real window: what a person sees and hears."""
import pytest

pytest.importorskip("PySide6.QtQuick")

from ui_helpers import (DRIVING, PARKED, WARNINGS, ScriptedFace, Window, settle)  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402


@pytest.fixture
def make():
    made = []
    WARNINGS.clear()

    def build(**options):
        window = Window(**options)
        made.append(window)
        return window

    yield build
    for window in made:
        window.close()
    assert WARNINGS == []


def sign_in_with_pin(w, name):
    w.click_text(name)
    w.type_pin()
    settle(2200)   # the greeting fades in, holds and out


def test_a_face_sign_in_greets_then_leaves_the_lock_screen(make):
    face = ScriptedFace()
    w = make(face=face, face_user=True)
    w.click_text("Jinseong")
    assert w.lock().property("faceMode") is True
    face.match(w.user("Jinseong").id)
    settle(600)
    assert w.lock().property("greeting") is True
    settle(2200)
    assert w.lock() is None
    assert w.bridge.session["active"] and w.bridge.face["mode"] == ""


def test_a_guest_has_the_guest_avatar_in_the_rail(make):
    w = make()
    w.click_text(w.txt("auth.guest"))
    settle(1800)
    assert w.avatar_in_rail().property("guest") is True


def test_every_session_opens_on_the_drive_page(make):
    w = make()
    sign_in_with_pin(w, "Minji")
    w.window.setProperty("page", 6)
    settle(100)
    w.bridge.signOut()
    settle(300)
    sign_in_with_pin(w, "Hyun")
    assert w.page() == 0


@pytest.mark.parametrize("language", ["ko", "en"])
def test_the_lock_screen_says_what_the_car_is_doing(make, language):
    w = make(language=language)
    texts = lambda: " | ".join(w.texts())   # noqa: E731
    assert w.txt("status.notConnected") in texts()
    w.connect(PARKED)
    expected = " · ".join([w.txt("status.car"), w.txt("gear.P"), w.txt("drive.status.ignition") + " " + w.txt("car.state.on")])
    assert expected in texts()
    w.car(DRIVING)
    assert w.txt("gear.2") in texts()
    w.car(None)
    settle(1500)
    assert w.txt("status.carSilent") in texts()


def test_an_alert_shows_over_the_lock_screen(make):
    w = make()
    w.connect(None)
    settle(1500)
    assert w.lock() is not None
    alert = w.bridge.alerts[0]
    assert w.txt(f"alert.{alert['key']}.title") in w.texts()


@pytest.mark.parametrize("language", ["ko", "en"])
def test_signing_in_makes_one_sound_not_two(make, language):
    w = make(language=language)
    w.click_text("Minji")
    w.audio.played.clear()
    w.type_pin("1111")
    # A tap per digit; the Enter that submits is answered by the session sound alone.
    assert w.audio.played == ["ui_tap"] * 4 + ["denied"]
    w.type_pin()
    settle(2200)
    assert w.audio.played[-1] == "welcome" and "ui_confirm" not in w.audio.played
    w.bridge.signOut()
    settle(300)
    w.audio.played.clear()
    w.click_text(w.txt("auth.guest"))
    assert w.audio.played == ["denied"]


def test_a_guest_sees_the_view_only_badge_without_a_connection(make):
    w = make()
    w.click_text(w.txt("auth.guest"))
    settle(1800)
    assert w.txt("auth.viewOnly") in w.texts()


@pytest.mark.parametrize("who, port, body", [
    ("guest", "COM5", "drive.offline.portChosen.body"),
    ("guest", "", "drive.offline.askAdmin.body"),        # choosing the port is an admin's job
    ("Jinseong", "", "drive.offline.notConnected.body"),
])
def test_the_drive_page_says_what_to_do_next(make, who, port, body):
    w = make(port=port)
    if who == "guest":
        w.click_text(w.txt("auth.guest"))
        settle(1800)
    else:
        sign_in_with_pin(w, who)
    assert w.txt(body) in w.texts()


def test_the_done_page_marks_a_chosen_port_that_is_not_connected_as_off(make):
    w = make(users=False)
    wizard = w.item("Onboarding_QMLTYPE")
    wizard.setProperty("step", 9)
    settle(600)
    rows = w.item("DoneStep_QMLTYPE").property("rows").toVariant()
    assert rows[2]["value"] == "COM5" and rows[2]["on"] is False


def open_menu(w):
    w.click(w.avatar_in_rail())


def test_the_profile_menu_cannot_change_user_while_the_car_is_driving(make):
    w = make(car=DRIVING)
    sign_in_with_pin(w, "Jinseong")
    w.connect(DRIVING)
    assert w.bridge.session["canChangeUser"] is False
    open_menu(w)
    assert w.txt("auth.shiftToP") in w.texts()
    sign_out = w.item("AppButton", lambda i: i.property("text") == w.txt("auth.signOut") and shown_item(i))
    assert sign_out.property("enabled") is False
    w.click_text("Minji")
    assert w.bridge.session["user"]["name"] == "Jinseong"


def shown_item(item):
    from ui_helpers import shown
    return shown(item)


def test_choosing_another_profile_in_the_menu_opens_its_sign_in(make):
    w = make(car=PARKED)
    sign_in_with_pin(w, "Jinseong")
    w.connect(PARKED)
    open_menu(w)
    assert w.txt("auth.shiftToP") not in w.texts()
    w.click_text("Minji")
    settle(400)
    assert w.bridge.session["active"] is False
    assert w.lock().property("selected")["name"] == "Minji"


def test_a_driver_sees_the_wheel_settings_read_only(make):
    w = make()
    sign_in_with_pin(w, "Minji")
    w.window.setProperty("page", 7)
    settle(300)
    screen = w.item("SettingsScreen_QMLTYPE")
    screen.setProperty("section", 2)
    settle(300)
    assert w.txt("auth.adminOnly") in w.texts()
    w.bridge.setSetting("interval_ms", 50)
    assert w.bridge.settings["interval_ms"] != 50
    assert w.toasts[-1] == ("error", w.txt("auth.adminOnly"))


def test_a_driver_sees_the_connection_settings_read_only(make):
    w = make()
    sign_in_with_pin(w, "Minji")
    w.window.setProperty("page", 3)
    settle(300)
    w.click_text(w.txt("connect.detail.title"))
    settle(300)
    assert w.txt("auth.adminOnly") in w.texts()


def test_a_silent_car_card_names_the_cause_for_this_kind_of_port(make):
    w = make()
    w.click_text(w.txt("auth.guest"))
    settle(1800)
    w.connect(None)
    settle(1500)
    fault = w.bridge.link["carFault"]
    assert fault and w.txt(f"health.reason.{fault}") in w.texts()


def test_the_wheel_hint_under_the_pin_pad_is_centred_on_it(make):
    w = make()
    w.click_text("Minji")
    settle(300)
    hint = w.item("QQuickText", lambda i: i.property("text") == w.txt("auth.pin.hint"))
    row, pad = hint.parentItem(), w.item("PinPad_QMLTYPE")
    left = row.mapToScene(row.childItems()[0].position()).x()
    right = row.mapToScene(hint.position()).x() + hint.property("contentWidth")
    centre = pad.mapToScene(pad.boundingRect().center()).x()
    assert abs((left + right) / 2 - centre) < 3


def press_wheel_button(w, number):
    from ui_helpers import screenshots
    w.wheel.value = screenshots.reading(buttons=1 << (number - 1))
    settle(150)
    w.wheel.value = screenshots.reading()
    settle(150)


def test_wheel_buttons_9_and_10_step_through_the_pages(make):
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.audio.played.clear()
    press_wheel_button(w, 10)
    assert w.page() == 1 and w.audio.played == ["ui_select"]    # as a click on the rail sounds
    press_wheel_button(w, 9)
    press_wheel_button(w, 9)
    assert w.page() == 7   # wraps from the first page to the last


def test_wheel_buttons_7_and_8_sound_as_the_clicks_they_stand_for(make):
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.audio.played.clear()
    press_wheel_button(w, 8)
    assert w.audio.played == ["ui_select"]     # as a click on the drive info
    press_wheel_button(w, 7)
    assert w.audio.played == ["ui_select"] * 2 and w.page() != 0


def test_wheel_button_11_closes_the_alert_on_the_banner(make):
    w = make()
    w.connect(None)
    settle(1500)
    key = w.bridge.alerts[0]["key"]
    w.audio.played.clear()
    press_wheel_button(w, 11)
    assert next(a for a in w.bridge.alerts if a["key"] == key)["dismissed"] is True
    assert w.audio.played == ["ui_tap"]     # as the banner's close button


def test_wheel_button_12_mutes_and_the_status_bar_says_so(make):
    w = make()
    sign_in_with_pin(w, "Jinseong")
    press_wheel_button(w, 12)
    assert w.bridge.muted is True and w.txt("status.muted") in w.texts()
    w.audio.played.clear()
    press_wheel_button(w, 12)
    assert w.bridge.muted is False and w.audio.played == ["ui_toggle"]   # the sound comes back with a toggle


def car_front_on_screen(w):
    from PySide6.QtCore import QPointF
    return w.item("CarTwin").mapToScene(QPointF(0, 0)).y()


def test_the_drive_view_leaves_room_ahead_when_driving_and_behind_when_reversing(make):
    from carlink.car_state import Gear, Status
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.connect(dict(DRIVING, output=0))
    settle(800)
    standing = car_front_on_screen(w)
    w.car(dict(DRIVING, output=31))
    settle(800)
    assert car_front_on_screen(w) > standing + 20          # the car sits lower, road ahead of it
    w.car(dict(DRIVING, gear=int(Gear.R), output=0, status=int(Status.IGNITION | Status.REVERSE_LIGHT)))
    settle(1200)
    standing = car_front_on_screen(w)
    w.car(dict(DRIVING, gear=int(Gear.R), output=-12, status=int(Status.IGNITION | Status.REVERSE_LIGHT)))
    settle(800)
    assert car_front_on_screen(w) < standing - 20          # the car sits higher, room behind it


def test_an_admin_sees_the_run_log_folder_in_settings(make):
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.click_text(w.txt("nav.settings"))
    settle(300)
    w.click_text(w.txt("settings.nav.logs"))
    settle(300)
    assert str(w.bridge._cockpit.log_dir) in w.texts() and w.txt("settings.logs.change") in w.texts()


def test_the_tyres_roll_forward_when_driving_and_back_when_reversing(make):
    from carlink.car_state import Gear, Status
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.connect(dict(DRIVING, output=31))
    start = w.item("CarTwin").property("roll")
    settle(500)
    forward = w.item("CarTwin").property("roll")
    assert forward > start + 5
    w.car(dict(DRIVING, gear=int(Gear.R), output=-12, status=int(Status.IGNITION | Status.REVERSE_LIGHT)))
    settle(1500)
    assert w.item("CarTwin").property("roll") < forward


def max_output(pct):
    """Byte 6 bits 2-7 as the car sends them: the max output in 2 % steps + 1."""
    return (pct // 2 + 1) << 2


def test_the_drive_gauge_says_the_max_output_the_potentiometer_sets_and_the_gears_share_of_it(make):
    from carlink.car_state import Gear, Limit
    from ui_helpers import screenshots
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.connect(DRIVING)
    assert w.txt("limit.gear") + " 71" + w.txt("unit.pct") in w.texts()          # an older sketch: the gear's cap
    w.car(dict(DRIVING, output=28, wiper=max_output(60), detail=screenshots.detail(Limit.POT, 0)))
    assert w.txt("drive.maxOutputOfGear").replace("%1", "60").replace("%2", "42") in w.texts()
    w.car(dict(DRIVING, gear=int(Gear.THIRD), wiper=max_output(60)))
    assert w.txt("drive.maxOutput").replace("%1", "60") in w.texts()             # third gear uses all of it
    w.car(dict(DRIVING, gear=int(Gear.P), output=0, wiper=max_output(60)))
    assert w.txt("drive.maxOutput").replace("%1", "60") in w.texts()             # and P still says it


def test_the_drive_gauges_numbers_run_to_the_max_output(make):
    from ui_helpers import walk
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.connect(DRIVING)

    def numbers():
        meter = w.item("PowerMeter")
        return sorted(int(i.property("text")) for i in walk(meter)
                      if i.metaObject().className().startswith("QQuickText") and i.property("text").lstrip("-").isdigit()
                      and i.property("text") != "31")
    assert numbers() == [-60, -40, -20, 0, 20, 40, 60, 80, 100]        # not reported: a full max output
    w.car(dict(DRIVING, wiper=max_output(60)))
    assert numbers() == [-20, 0, 20, 40, 60]                           # reverse reaches -36
    w.car(dict(DRIVING, wiper=max_output(30)))
    assert numbers() == [-10, 0, 10, 20, 30]


def test_the_pedal_numbers_on_the_wheel_page_do_not_move_what_is_beside_them(make):
    from PySide6.QtCore import QPointF
    from ui_helpers import screenshots
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.window.setProperty("page", [p["key"] for p in w.window.property("pages").toVariant()].index("wheel"))
    settle(400)

    def edges():
        return [round(bar.mapToScene(QPointF(0, 0)).x(), 1) for bar in w.items("PedalBar")]
    w.wheel.value = screenshots.reading(brake=0x0800, accel=0x0800)        # one digit each
    settle(400)
    narrow = edges()
    w.wheel.value = screenshots.reading(brake=0xFFFF, accel=0xFFFF)        # 100 each
    settle(400)
    assert len(narrow) == 2 and edges() == narrow


def test_the_run_time_meter_is_the_gauges_twin_and_the_facts_line_up_with_the_pedals(make):
    from PySide6.QtCore import QPointF
    from ui_helpers import walk
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.connect(DRIVING)
    settle(500)
    gauge, timer = w.item("PowerMeter"), w.item("RunMeter")

    def centre(item):
        return item.mapToScene(QPointF(item.property("cx"), item.property("cy")))
    assert abs(centre(gauge).y() - centre(timer).y()) < 0.5
    assert abs(gauge.property("radius") - timer.property("radius")) < 0.5
    # Their numbers stand on one line, and so do their captions under them.
    readings = [next(i for i in walk(dial) if i.metaObject().className().startswith("CentredReading"))
                for dial in (gauge, timer)]
    assert abs(readings[0].mapToScene(QPointF(0, 0)).y() - readings[1].mapToScene(QPointF(0, 0)).y()) < 0.5
    pedal = w.item("BarLine", lambda i: i.property("label") == w.txt("drive.pedal.accel"))
    facts = w.item("QQuickColumn", lambda i: i.objectName() == "driveFacts")
    assert abs(pedal.mapToScene(QPointF(0, 0)).y() - facts.mapToScene(QPointF(0, 0)).y()) < 1.5


def test_the_run_time_meter_has_a_halo_while_the_clock_runs_and_none_once_the_ignition_is_off(make):
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.connect(DRIVING)
    settle(500)
    ring = w.item("RunMeter")
    assert ring.property("haloReach") == 1 and len(w.items("RadialTick")) == ring.property("haloTicks")
    w.car(dict(DRIVING, status=0))
    settle(300)
    assert ring.property("haloReach") == 0 and w.items("RadialTick") == []


def test_the_gauge_reading_is_centred_from_the_number_to_the_unit_and_the_park_distance_on_its_captions(make):
    from PySide6.QtCore import QPointF
    from carlink.car_state import Gear
    from ui_helpers import shown, walk
    w = make()
    sign_in_with_pin(w, "Jinseong")

    def text_item(text):
        return next(i for i in walk(w.window.contentItem())
                    if i.metaObject().className() == "QQuickText" and i.property("text") == text and shown(i))

    def pair_centre(number, unit):
        left = number.mapToScene(QPointF(0, 0)).x()
        unit_item = next(i for i in number.parentItem().childItems() if i.property("text") == unit)
        return (left + unit_item.mapToScene(QPointF(unit_item.width(), 0)).x()) / 2

    w.connect(dict(DRIVING, gear=int(Gear.R), rear=64, output=-12))
    settle(600)
    meter = w.item("PowerMeter")
    # Within a pixel: odd widths are snapped to whole pixels.
    assert abs(pair_centre(text_item("-12"), w.txt("unit.pct")) - meter.mapToScene(QPointF(meter.property("cx"), 0)).x()) <= 1
    # The park distance stands on one axis with its captions: the number centred, the unit hanging after it.
    park = text_item("64")
    caption = text_item(w.txt("drive.rear"))
    assert abs(park.mapToScene(QPointF(park.width() / 2, 0)).x() - caption.mapToScene(QPointF(caption.width() / 2, 0)).x()) <= 1


def test_the_rear_distance_and_the_link_stand_under_the_timer_as_the_pedals_do_under_the_gauge(make):
    from PySide6.QtCore import QPointF
    from carlink.car_state import Gear
    w = make()
    sign_in_with_pin(w, "Jinseong")

    def line(key):
        return w.item("BarLine", lambda i: i.property("label") == w.txt(key))

    def level(a, b):
        return abs(a.mapToScene(QPointF(0, 0)).y() - b.mapToScene(QPointF(0, 0)).y()) < 1.5
    w.connect(dict(DRIVING, rear=150))      # nothing within the sonar's range: the line is there, empty
    settle(500)
    rear, link = line("drive.rear"), line("drive.link")
    assert (rear.property("value"), rear.property("pct")) == ("150", 0)
    assert link.property("pct") > 0 and int(link.property("value")) > 0
    assert level(rear, line("drive.pedal.accel")) and level(link, line("drive.pedal.brake"))
    w.car(dict(DRIVING, gear=int(Gear.R), rear=40, output=-10))     # reversing: still there, filling as it nears
    settle(600)
    assert line("drive.rear").property("value") == "40" and 0 < line("drive.rear").property("pct") < 100


def test_the_engaged_gears_two_lines_sit_under_the_centre_of_its_strokes(make):
    import numpy as np
    from PySide6.QtCore import QPointF
    from carlink.car_state import Gear
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.connect(DRIVING)

    def ink_centre(band):
        """The centre of what is drawn in band, to a fraction of a pixel by the cover of its edge pixels."""
        bg = np.median(band)
        cover = np.clip((band.max(axis=0) - bg) / (band.max() - bg), 0, 1)
        cols = np.nonzero(cover > 0.02)[0]
        left, right = cols.min() + 1 - cover[cols.min()], cols.max() + cover[cols.max()]
        return (left + right) / 2
    for index, gear in enumerate(Gear):
        w.car(dict(DRIVING, gear=int(gear), output=0))
        settle(600)
        strip = w.item("GearStrip")
        cell = strip.width() / len(Gear)
        origin = strip.mapToScene(QPointF(index * cell, 0))
        image = w.window.grabWindow().convertToFormat(QImage.Format_Grayscale8)
        assert image.width() == w.window.width()
        rows = np.frombuffer(image.constBits(), dtype=np.uint8).reshape(image.height(), image.bytesPerLine())
        area = rows[int(origin.y()):int(origin.y() + strip.height()), int(origin.x()):int(origin.x() + cell)].astype(float)
        lines_at = int(strip.height()) - 8                  # the two lines are at the strip's foot
        # Edge pixels read a curve's outermost point (P's bowl, 2, 3) a little short, so the strokes measure up to
        # about 0.4 px left of where the font puts them.
        assert abs(ink_centre(area[:lines_at]) - ink_centre(area[lines_at:])) <= 0.6, gear.name


def test_an_admin_removes_every_user_and_the_first_start_screens_open(make):
    w = make()
    sign_in_with_pin(w, "Jinseong")
    w.window.setProperty("page", 7)
    settle(300)
    w.item("SettingsScreen_QMLTYPE").setProperty("section", 6)
    settle(300)
    w.click_text(w.txt("auth.um.removeAll"))
    assert w.txt("auth.um.removeAllTitle") in w.texts()
    before = len(w.audio.played)
    w.click_text(w.txt("auth.um.removeAllConfirm"))
    settle(800)
    assert w.cockpit.first_run and not w.bridge.session["active"]
    assert w.item("Onboarding_QMLTYPE") is not None and w.txt("auth.um.removeAll") not in w.texts()
    assert "goodbye" in w.audio.played[before:]


def test_quitting_after_a_confirm_dialog_was_open_does_not_crash():
    """In its own process, torn down as app/main.py does, so a crash on the way out fails this test."""
    import subprocess
    import sys
    import textwrap
    from pathlib import Path
    script = textwrap.dedent("""
        from ui_helpers import Window, settle
        from test_ui_account import sign_in_with_pin
        w = Window()
        sign_in_with_pin(w, "Jinseong")
        w.window.setProperty("page", 7)
        settle(300)
        w.item("SettingsScreen_QMLTYPE").setProperty("section", 6)
        settle(300)
        w.click_text(w.txt("auth.um.removeAll"))
        assert w.txt("auth.um.removeAllTitle") in w.texts()
        w.bridge.close()
        del w.window, w.engine
        settle(50)
    """)
    done = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).parent, capture_output=True, timeout=120)
    assert done.returncode == 0, done.stderr.decode(errors="replace")[-2000:]


def test_coming_back_to_the_users_after_an_enrolment_says_nothing_more(make):
    from PySide6.QtCore import QMetaObject
    from faceid import EnrollmentView, Snapshot
    face = ScriptedFace()
    w = make(face=face)
    sign_in_with_pin(w, "Jinseong")
    w.window.setProperty("page", 7)
    settle(300)
    screen = w.item("SettingsScreen_QMLTYPE")
    screen.setProperty("section", 6)
    settle(300)
    row = w.item("UserRow", lambda i: i.property("user")["name"] == "Minji")
    QMetaObject.invokeMethod(row, "faceRequested")         # the row's "enrol face" action opens the sheet
    settle(300)
    assert w.bridge.face["mode"] == "enroll"
    for stage, step in [("enrolling", "face.enroll.look_straight"), ("enrolling", "face.enroll.turn_left"),
                        ("enrolling", "face.enroll.turn_right"), ("enrolled", "face.enroll.done")]:
        face.snap = Snapshot(EnrollmentView(stage, step, 0.5, None, (), (), "", step, (), ""), None, "", True)
        w.bridge.tick()
        settle(30)
    settle(1800)                               # the sheet shows the result, then closes
    steps = ["voice.ko.face.enroll." + key for key in ("look_straight", "turn_left", "turn_right", "done")]
    assert w.audio.said == steps
    screen.setProperty("section", 0)             # leaving and reopening the users builds a new face sheet
    settle(300)
    screen.setProperty("section", 6)
    settle(300)
    assert w.audio.said == steps
