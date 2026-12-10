"""The bridge's face wiring with a scripted FaceService: what QML sees, and what a finished flow
does to the accounts. The flows themselves are tested in test_faceid_*."""
import os
import sys
from pathlib import Path

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtGui")

from PySide6.QtGui import QGuiApplication  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import strings  # noqa: E402
from bridge import CAMERA_ERROR_PROMPT, Bridge  # noqa: E402
from carlink.cockpit import Cockpit  # noqa: E402
from carlink.sound import NullAudio  # noqa: E402
from carlink.users import FACE_BYTES  # noqa: E402
from faceid import EnrollmentView, RecognitionView, Snapshot  # noqa: E402
from wheel import WheelInput  # noqa: E402

PIN = "2580"
TEMPLATE = np.ones(128, dtype=np.float32).tobytes()
assert len(TEMPLATE) == FACE_BYTES


class NoWheel:
    label = "none"

    def devices(self):
        return []

    def read(self, device_id):
        return None

    def problem(self):
        return ""

    def close(self):
        pass


class ScriptedFace:
    def __init__(self, available=(True, "")):
        self._available = available
        self.snap = Snapshot(None, None, "", False)
        self.started = []
        self.stops = 0

    def available(self):
        return self._available

    def start_enrollment(self, existing):
        self.started.append(("enroll", dict(existing)))
        self.snap = Snapshot(None, None, "", True)

    def start_recognition(self, enrolled):
        self.started.append(("recognize", dict(enrolled)))
        self.snap = Snapshot(None, None, "", True)

    def stop(self):
        self.stops += 1
        self.snap = Snapshot(self.snap.view, self.snap.preview, self.snap.error, False)

    def snapshot(self):
        return self.snap


def enrolled_view(stage="enrolled", poses=("front", "left", "right"), step="face.enroll.done"):
    return EnrollmentView(stage, "face.enroll.done", 1.0, (0.3, 0.2, 0.4, 0.5), (), tuple(poses), "", step,
                          (TEMPLATE,) * 3 if stage == "enrolled" else (), "")


def matched_view(user_id):
    return RecognitionView("matched", "face.matched", 1.0, None, (), user_id, 0.8, user_id)


@pytest.fixture(scope="module")
def app():
    yield QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture
def made(app, tmp_path):
    cockpit = Cockpit(WheelInput(NoWheel()), NullAudio(), "", tmp_path / "settings.json", tmp_path / "logs",
                      users_path=tmp_path / "users.json")
    admin = cockpit.add_user("Admin", "admin", 0, PIN)
    face = ScriptedFace()
    bridge = Bridge(cockpit, strings.load(), list_ports=lambda: [], face=face)
    yield cockpit, bridge, face, admin
    bridge.close()


def test_enrolment_progress_reaches_qml_and_the_finished_templates_are_saved_once(made):
    cockpit, bridge, face, admin = made
    bridge.startFaceEnroll(admin.id)
    assert face.started == [("enroll", {})]
    assert (bridge.face["mode"], bridge.face["stage"]) == ("enroll", "starting")

    preview = np.zeros((4, 6, 3), dtype=np.uint8)
    face.snap = Snapshot(enrolled_view("enrolling", poses=("front",), step="face.enroll.turn_left"), preview, "", True)
    bridge.tick()
    shown = bridge.face
    assert shown["poses"] == {"front": True, "left": False, "right": False}
    assert shown["box"] == {"x": 0.3, "y": 0.2, "w": 0.4, "h": 0.5} and shown["frame"] == 1
    assert bridge.face_preview().width() == 6

    face.snap = Snapshot(enrolled_view(), preview, "", True)
    bridge.tick()
    bridge.tick()
    assert bridge.face["done"] and face.stops == 1
    assert cockpit.users[0].faces == (TEMPLATE,) * 3
    assert bridge.session["users"][0]["hasFace"]


class Speaking(NullAudio):
    def __init__(self):
        self.said = []

    def say(self, name):
        self.said.append(name)


def test_each_enrolment_step_is_spoken_once_and_a_new_enrolment_starts_over(app, tmp_path):
    audio = Speaking()
    cockpit = Cockpit(WheelInput(NoWheel()), audio, "", tmp_path / "settings.json", tmp_path / "logs",
                      users_path=tmp_path / "users.json")
    cockpit.set_setting("language", "ko")
    admin = cockpit.add_user("Admin", "admin", 0, PIN)
    face = ScriptedFace()
    bridge = Bridge(cockpit, strings.load(), list_ports=lambda: [], face=face)

    def show(stage, prompt, step):
        templates = (TEMPLATE,) * 3 if stage == "enrolled" else ()
        face.snap = Snapshot(EnrollmentView(stage, prompt, 0.5, None, (), (), "", step, templates, ""), None, "", True)
        bridge.tick()

    try:
        bridge.startFaceEnroll(admin.id)
        bridge.tick()
        for stage, prompt, step in [("enrolling", "face.enroll.look_straight", "face.enroll.look_straight"),
                                    ("enrolling", "face.hold_still", "face.enroll.look_straight"),
                                    ("enrolling", "face.enroll.turn_left", "face.enroll.turn_left"),
                                    ("enrolling", "face.too_dark", "face.enroll.turn_left"),
                                    ("enrolling", "face.enroll.turn_left", "face.enroll.turn_left"),
                                    ("enrolling", "face.enroll.turn_right", "face.enroll.turn_right"),
                                    ("enrolled", "face.enroll.done", "face.enroll.done")]:
            show(stage, prompt, step)
        bridge.tick()
        bridge.tick()                            # the finished flow stays on show
        steps = ["voice.ko.face.enroll." + key for key in ("look_straight", "turn_left", "turn_right", "done")]
        assert audio.said == steps and cockpit.users[0].faces == (TEMPLATE,) * 3
        bridge.startFaceEnroll(admin.id)
        show("enrolling", "face.enroll.look_straight", "face.enroll.look_straight")
        assert audio.said == steps + ["voice.ko.face.enroll.look_straight"]
    finally:
        bridge.close()


def test_recognition_signs_the_matched_user_in(made):
    cockpit, bridge, face, admin = made
    cockpit.set_faces(admin.id, (TEMPLATE,) * 5)
    cockpit.sign_out()
    bridge.startFaceSignIn()
    assert list(face.started[0][1]) == [admin.id]
    face.snap = Snapshot(matched_view(admin.id), None, "", True)
    bridge.tick()
    assert cockpit.user.id == admin.id and bridge.session["mayDrive"]
    assert bridge.face["userId"] == admin.id


def test_a_camera_error_is_shown_as_a_failure_with_its_reason(made):
    _, bridge, face, admin = made
    bridge.startFaceEnroll(admin.id)
    face.snap = Snapshot(None, None, "camera 0 could not be opened", False)
    bridge.tick()
    assert bridge.face["failed"] and bridge.face["prompt"] == CAMERA_ERROR_PROMPT
    assert bridge.face["reason"] == "camera 0 could not be opened"
    bridge.stopFace()
    assert bridge.face["mode"] == "" and not bridge.face["failed"]


def test_nothing_starts_when_face_sign_in_is_unavailable(app, tmp_path):
    cockpit = Cockpit(WheelInput(NoWheel()), NullAudio(), "", tmp_path / "s.json", tmp_path / "logs",
                      users_path=tmp_path / "u.json")
    face = ScriptedFace(available=(False, "face models are missing"))
    bridge = Bridge(cockpit, strings.load(), list_ports=lambda: [], face=face)
    bridge.startFaceSignIn()
    assert face.started == [] and bridge.face["reason"] == "face models are missing"
    bridge.close()


def test_a_failed_recognition_is_announced_once_as_denied(made):
    cockpit, bridge, face, admin = made
    cockpit.set_faces(admin.id, (TEMPLATE,) * 5)
    cockpit.sign_out()
    calls = []
    cockpit.face_rejected = lambda: calls.append("denied")
    bridge.startFaceSignIn()
    face.snap = Snapshot(RecognitionView("failed", "face.failed.timeout", 0.0, None, (), "", 0.1, ""),
                         None, "", False)
    bridge.tick()
    bridge.tick()
    assert calls == ["denied"] and cockpit.user is None


# ---------- the car-camera greeter ----------

class ScriptedGreeter:
    def __init__(self):
        self.started, self.stops, self.due = [], 0, []

    def start(self, frames, enrolled):
        self.started.append(sorted(enrolled))

    def stop(self):
        self.stops += 1

    def take(self):
        due, self.due = self.due, []
        return due


def scene(gear="P", camera="live", live=True):
    from types import SimpleNamespace
    from carlink.car_state import Gear
    state = None if gear is None else SimpleNamespace(gear=Gear[gear])
    return SimpleNamespace(state=state, live=live, camera=SimpleNamespace(state=camera))


@pytest.fixture
def greeting(app, tmp_path):
    cockpit = Cockpit(WheelInput(NoWheel()), NullAudio(), "", tmp_path / "settings.json", tmp_path / "logs",
                      users_path=tmp_path / "users.json")
    admin = cockpit.add_user("Minji", "admin", 0, PIN)
    cockpit.set_faces(admin.id, (TEMPLATE,) * 5)
    spotter = ScriptedGreeter()
    bridge = Bridge(cockpit, strings.load(), list_ports=lambda: [], face=ScriptedFace(), greeter=spotter)
    yield cockpit, bridge, spotter, admin
    bridge.close()


def test_the_greeter_runs_only_in_the_welcome_scene(greeting):
    cockpit, bridge, spotter, admin = greeting
    for frame in (scene(gear="FIRST"), scene(camera="connecting"), scene(live=False)):
        bridge._follow_greeter(frame)
    assert spotter.started == []
    bridge._follow_greeter(scene())
    bridge._follow_greeter(scene(gear=None))
    assert spotter.started == [[admin.id]]
    bridge._follow_greeter(scene(gear="R"))
    assert spotter.stops >= 1
    cockpit.set_setting("camera_greeting", False)
    bridge._follow_greeter(scene())
    assert spotter.started == [[admin.id]]


def test_a_greeting_reaches_the_cockpit_and_a_toast(greeting):
    cockpit, bridge, spotter, admin = greeting
    toasts, greeted = [], []
    bridge.toast.connect(lambda level, text: toasts.append(text))
    real = cockpit.greet
    cockpit.greet = lambda user_id: greeted.append(user_id) or real(user_id)
    bridge._follow_greeter(scene())
    spotter.due = [admin.id, "removed-meanwhile"]
    bridge._follow_greeter(scene())
    assert greeted == [admin.id, "removed-meanwhile"] and toasts == ["Minji 님, 반가워요"]


def test_new_faces_restart_the_greeter_with_them(greeting):
    cockpit, bridge, spotter, admin = greeting
    bridge._follow_greeter(scene())
    other = cockpit.add_user("Bo", "driver", 1, "1357")
    cockpit.set_faces(other.id, (TEMPLATE,) * 5)
    bridge._follow_greeter(scene())
    assert spotter.started == [[admin.id], sorted([admin.id, other.id])]


def test_wheel_buttons_7_and_8_reach_qml_as_their_signals(made):
    import dataclasses
    from carlink.cockpit import INFO_BUTTON, VIEW_BUTTON, button_mask
    cockpit, bridge, face, admin = made
    heard = []
    bridge.viewPressed.connect(lambda: heard.append("view"))
    bridge.infoPressed.connect(lambda: heard.append("info"))
    real = cockpit.tick
    for buttons in (button_mask(INFO_BUTTON), button_mask(VIEW_BUTTON) | button_mask(INFO_BUTTON), 0):
        cockpit.tick = lambda buttons=buttons: dataclasses.replace(real(), pressed=buttons)
        bridge.tick()
    assert heard == ["info", "view", "info"]


def test_a_recognised_sign_in_ends_the_face_flow_for_good(made):
    cockpit, bridge, face, admin = made
    cockpit.set_faces(admin.id, (TEMPLATE,) * 5)
    cockpit.sign_out()
    bridge.startFaceSignIn()
    face.snap = Snapshot(matched_view(admin.id), None, "", True)
    bridge.tick()
    bridge.tick()
    assert bridge.face["mode"] == "" and not bridge.face["done"]


def test_unavailable_reasons_have_a_key_in_both_languages(tmp_path):
    from bridge import face_reason_key
    from faceid import engine
    models = tmp_path / "none"
    texts = {"opencv is not installed": "face.reason.no_opencv",
             "face sign-in needs OpenCV: No module named 'numpy'": "face.reason.no_opencv",
             engine.available(models)[1]: "face.reason.no_models" if engine.available(models)[1] else "",
             "camera 0 could not be opened": ""}
    for reason, key in texts.items():
        assert face_reason_key(reason) == key
    text = strings.load()
    assert "face.reason.no_opencv" in text["ko"] and "face.reason.no_models" in text["en"]


def test_the_face_map_carries_the_reason_key(app, tmp_path):
    cockpit = Cockpit(WheelInput(NoWheel()), NullAudio(), "", tmp_path / "s.json", tmp_path / "logs",
                      users_path=tmp_path / "u.json")
    bridge = Bridge(cockpit, strings.load(), list_ports=lambda: [], face=None,
                    face_reason="face sign-in needs OpenCV: x")
    assert bridge.face["reasonKey"] == "face.reason.no_opencv"
    bridge.close()


def test_a_refusal_reaches_qml_as_a_toast_in_the_interface_language(made):
    cockpit, bridge, face, admin = made
    bob = cockpit.add_user("Bob", "driver", 1, "2222")
    cockpit.sign_out()
    cockpit.sign_in_pin(bob.id, "2222")
    toasts = []
    bridge.toast.connect(lambda level, text: toasts.append((level, text)))
    bridge.setSetting("port", "COM9")
    assert toasts == [("error", strings.load()["ko"]["auth.adminOnly"])]
    assert bridge.settings["port"] == ""
    assert bridge.session["canChangeUser"] is True and bridge.session["changeUserBlocker"] == ""
