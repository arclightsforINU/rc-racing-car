"""The real window (Main.qml with Cockpit and Bridge) over a scripted car, wheel, audio and face
service, driven by bridge slots and real mouse and key events. Used by test_ui_account.py."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEventLoop, QPointF, Qt, QTimer, QUrl, QtMsgType, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "tools")]

import numpy as np  # noqa: E402

import main as app_main  # noqa: E402
import screenshots  # noqa: E402
import strings as strings_mod  # noqa: E402
from bridge import Bridge, CameraImageProvider, FacePreviewProvider  # noqa: E402
from camera_helpers import FakeCamera  # noqa: E402
from carcam.snapshot import CameraSnapshot  # noqa: E402
from carlink.car_state import Gear, HeadlightMode, Limit, Status  # noqa: E402
from carlink.cockpit import Cockpit  # noqa: E402
from carlink.sound import NullAudio  # noqa: E402
from faceid import RecognitionView, Snapshot  # noqa: E402
from wheel import WheelInput  # noqa: E402

PIN = "2580"
PARKED = dict(gear=int(Gear.P), status=int(Status.IGNITION),
              detail=screenshots.detail(Limit.PARK, HeadlightMode.AUTO), rear=150)
DRIVING = dict(gear=int(Gear.SECOND), status=int(Status.IGNITION | Status.HEADLIGHT), output=31, steering=-14,
               detail=screenshots.detail(Limit.GEAR, HeadlightMode.AUTO), rear=96, run_time=318)
FACE_TEMPLATE = np.ones(128, dtype=np.float32).tobytes()

_app = None
WARNINGS = []
KEEP = []


def application():
    global _app
    if _app is None:
        QQuickStyle.setStyle("Basic")
        _app = QGuiApplication.instance() or QGuiApplication([])
        app_main.load_fonts()

        def handler(kind, context, message):
            if kind != QtMsgType.QtDebugMsg and ".qml" in (message + str(context.file or "")):
                WARNINGS.append(message)
        qInstallMessageHandler(handler)
    return _app


def settle(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def settle_until(condition, timeout_ms):
    """Runs the event loop until condition() holds or timeout_ms passes; returns whether it held."""
    for _ in range(0, timeout_ms, 50):
        if condition():
            return True
        settle(50)
    return condition()


class RecordingAudio(NullAudio):
    def __init__(self):
        self.played = []
        self.said = []

    def play(self, name):
        self.played.append(name)

    def say(self, name):
        self.said.append(name)


class ScriptedFace:
    """A FaceService that is available and scans until match() says who it saw."""

    def __init__(self):
        self.snap = Snapshot(None, None, "", False)

    def available(self):
        return (True, "")

    def start_enrollment(self, existing):
        self.snap = Snapshot(None, None, "", True)

    def start_recognition(self, enrolled):
        self.snap = Snapshot(None, None, "", True)

    def stop(self):
        self.snap = Snapshot(self.snap.view, self.snap.preview, self.snap.error, False)

    def snapshot(self):
        return self.snap

    def match(self, user_id):
        view = RecognitionView("matched", "face.matched", 1.0, None, (), user_id, 0.8, user_id)
        self.snap = Snapshot(view, None, "", True)


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def shown(item):
    while item is not None:
        if not item.isVisible() or item.opacity() <= 0.01:
            return False
        item = item.parentItem()
    return True


class Window:
    """users: Jinseong (admin, enrolled face when face_user), Minji and Hyun (drivers), nobody signed in."""

    def __init__(self, car=None, users=True, face=None, face_user=False, language="ko", port="COM5",
                 face_reason="opencv is not installed"):
        application()
        self.tmp = tempfile.TemporaryDirectory()
        work = Path(self.tmp.name)
        self.port = screenshots.ScenePort(car)
        self.audio = RecordingAudio()
        self.wheel = screenshots.SceneWheel(screenshots.reading())
        self.cockpit = cockpit = Cockpit(
            WheelInput(self.wheel), self.audio, "", work / "settings.json", work / "logs",
            open_port=lambda device: self.port, users_path=work / "users.json",
            camera_factory=lambda: FakeCamera(CameraSnapshot()), photo_dir=work / "photos")
        if port:
            cockpit.set_setting("port", port)
        cockpit.set_setting("language", language)
        if users:
            cockpit.add_user("Jinseong", "admin", 0, PIN)
            if face_user:
                cockpit.set_faces(cockpit.users[0].id, [FACE_TEMPLATE] * 5)
            cockpit.add_user("Minji", "driver", 2, PIN)
            cockpit.add_user("Hyun", "driver", 4, PIN)
            cockpit.sign_out()
        self.face = face
        self.bridge = Bridge(cockpit, strings_mod.load(), list_ports=lambda: [], face=face, face_reason=face_reason,
                             parent=_app)
        self.engine = QQmlApplicationEngine()
        self.engine.addImageProvider("face", FacePreviewProvider(self.bridge))
        self.engine.addImageProvider("camera", CameraImageProvider(self.bridge))
        self.engine.rootContext().setContextProperty("backend", self.bridge)
        self.engine.load(QUrl.fromLocalFile(str(ROOT / "app" / "qml" / "Main.qml")))
        self.window = self.engine.rootObjects()[0]
        self.window.resize(1280, 800)
        self.toasts = []
        self.bridge.toast.connect(lambda level, text: self.toasts.append((level, text)))
        self.bridge.start()
        settle(500)

    def close(self):
        self.bridge.close()
        self.window.close()
        # Kept alive, but hidden all the way down, so animations that run while shown (the run ring's halo,
        # the face scan) stop and do not slow the tests that follow.
        self.window.contentItem().setVisible(False)
        KEEP.append((self.engine, self.bridge, self.window, self.tmp))
        settle(50)

    def user(self, name):
        return next(u for u in self.cockpit.users if u.name == name)

    def txt(self, key):
        return self.bridge.strings[key]

    def connect(self, fields):
        self.port.fields = fields
        self.bridge.connectCar()
        settle(700)

    def car(self, fields):
        self.port.fields = fields
        settle(500)

    def items(self, prefix, pred=None):
        return [i for i in walk(self.window.contentItem())
                if i.metaObject().className().startswith(prefix) and (pred is None or pred(i))]

    def item(self, prefix, pred=None):
        found = self.items(prefix, pred)
        return found[0] if found else None

    def texts(self):
        return [i.property("text") for i in walk(self.window.contentItem())
                if i.metaObject().className().startswith("QQuickText") and shown(i) and i.property("text")]

    def click(self, item):
        point = item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()
        QTest.mouseClick(self.window, Qt.LeftButton, Qt.NoModifier, point)
        settle(350)

    def click_text(self, text):
        target = self.item("QQuickText", lambda i: i.property("text") == text and shown(i))
        assert target is not None, f"no visible text {text!r} in {self.texts()}"
        self.click(target)

    def type_pin(self, pin=PIN):
        for digit in pin:
            QTest.keyClick(self.window, getattr(Qt, f"Key_{digit}"))
            settle(30)
        QTest.keyClick(self.window, Qt.Key_Return)
        settle(100)

    def lock(self):
        return self.item("LockScreen_QMLTYPE")

    def page(self):
        return self.window.property("page")

    def avatar_in_rail(self):
        return [i for i in walk(self.item("NavRail")) if i.metaObject().className().startswith("Avatar")][-1]
