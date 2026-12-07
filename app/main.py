"""Starts the program for the real car. From the WheelMonitor folder: python app/main.py
(app/demo.py starts the demo build, which runs the same way with a simulated car)."""
from __future__ import annotations

import logging
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional

# A PyInstaller build unpacks the same tree (app/qml, app/fonts, ...) under sys._MEIPASS.
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

from PySide6.QtCore import QTimer, QUrl  # noqa: E402
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

import applog  # noqa: E402
import strings  # noqa: E402
from bridge import Bridge, CameraImageProvider, FacePreviewProvider  # noqa: E402
from carlink import paths  # noqa: E402
from carlink.cockpit import Cockpit  # noqa: E402
from carlink.link import open_serial  # noqa: E402
from carlink.ports import list_serial_ports  # noqa: E402
from carlink.sound import open_audio  # noqa: E402
from wheel import WheelBackend, WheelInput, open_backend  # noqa: E402

APP_DIR = ROOT / "app"
FONTS = ("PretendardVariable.ttf", "JetBrainsMono.ttf")


def load_fonts() -> None:
    for name in FONTS:
        QFontDatabase.addApplicationFont(str(APP_DIR / "fonts" / name))
    QGuiApplication.setFont(QFont("Pretendard Variable"))


def open_face():
    """The webcam FaceService and the car-camera Greeter, or None, None and the reason when OpenCV
    is missing."""
    try:
        from faceid import SPOT_MIN_FACE_WIDTH, Camera, FaceEngine, FaceService, Greeter
    except ImportError as error:
        return None, None, f"face sign-in needs OpenCV: {error}"
    return (FaceService(FaceEngine(), Camera, time.monotonic),
            Greeter(FaceEngine(min_face_width=SPOT_MIN_FACE_WIDTH), time.monotonic), "")


@dataclass(frozen=True)
class Edition:
    """What one build of the program reads and drives: its data folder, the wheel and the car's port."""
    folder: str
    open_wheel: Callable[[], WheelBackend]
    open_port: Callable[[str], object]
    list_ports: Callable[[], List[Dict]]
    demo: Optional[Dict] = None                                  # backend.demo; None: the real program
    attach: Callable[[QGuiApplication], None] = lambda app: None  # runs once the app exists


PROGRAM = Edition(paths.PROGRAM_FOLDER, open_backend, open_serial, list_serial_ports)


def build(cockpit: Cockpit, app: QGuiApplication, face=None, face_reason: str = "", greeter=None,
          list_ports: Callable[[], List[Dict]] = list_serial_ports, demo: Optional[Dict] = None):
    """The engine and bridge around a cockpit; tools/screenshots.py builds the same way."""
    bridge = Bridge(cockpit, strings.load(), list_ports=list_ports, face=face, face_reason=face_reason,
                    greeter=greeter, demo=demo, parent=app)
    engine = QQmlApplicationEngine()
    engine.addImageProvider("face", FacePreviewProvider(bridge))
    engine.addImageProvider("camera", CameraImageProvider(bridge))
    engine.rootContext().setContextProperty("backend", bridge)
    engine.load(QUrl.fromLocalFile(str(APP_DIR / "qml" / "Main.qml")))
    if not engine.rootObjects():
        raise SystemExit("the window failed to load")
    return engine, bridge


def run(edition: Edition) -> int:
    paths.use(edition.folder)
    applog.setup(applog.default_log_path())
    logging.getLogger(__name__).info("RC Cockpit starting (%s)", edition.folder)
    # One control style on every platform: the native Windows and macOS styles differ.
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("RC Cockpit")
    app.setOrganizationName("WheelMonitor")
    load_fonts()
    edition.attach(app)
    audio, audio_error = open_audio()
    cockpit = Cockpit(WheelInput(edition.open_wheel()), audio, audio_error, open_port=edition.open_port)
    face, greeter, face_reason = open_face()
    engine, bridge = build(cockpit, app, face, face_reason, greeter, list_ports=edition.list_ports, demo=edition.demo)
    bridge.start()
    # Queued, so it starts with the event loop, just as the first window is shown.
    QTimer.singleShot(0, cockpit.startup_sound)
    code = app.exec()
    bridge.close()
    del engine
    return code


def main() -> int:
    return run(PROGRAM)


if __name__ == "__main__":
    sys.exit(main())
