"""The circuit check wizard on the real window, with a car that answers test frames: every screen type
renders without QML warnings in both languages, and leaving the page ends the check."""
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtQuick")

from PySide6.QtCore import QEventLoop, QTimer, QtMsgType, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "tools")]

import main as app_main  # noqa: E402
import screenshots  # noqa: E402

# One scene per kind of screen.
SCENES = ("circuit-intro", "circuit-blocked", "circuit-lamp", "circuit-steer", "circuit-wiper", "circuit-pot",
          "circuit-light", "circuit-sonar", "circuit-lift", "circuit-esc", "circuit-fail-lamp", "circuit-fail-sonar",
          "circuit-refused", "circuit-results")


@pytest.fixture(scope="module")
def app():
    QQuickStyle.setStyle("Basic")
    application = QGuiApplication.instance() or QGuiApplication([])
    app_main.load_fonts()
    yield application


def settle(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def open_scene(app, name, tmp_path, language="ko"):
    cockpit = screenshots.build_cockpit(screenshots.CIRCUIT_SCENES[name], tmp_path)
    cockpit.set_setting("language", language)
    engine, bridge = app_main.build(cockpit, app)
    window = engine.rootObjects()[0]
    bridge.start()
    settle(300)   # the health rows exist before the Diagnostics page loads, as in tests/test_ui.py
    window.setProperty("page", screenshots.PAGES.index("diagnostics"))
    settle(300)
    return cockpit, engine, bridge, window


def close_scene(engine, bridge):
    bridge.close()
    engine.deleteLater()
    settle(20)


@pytest.mark.parametrize("name", SCENES)
def test_every_screen_renders_without_qml_warnings(app, name, tmp_path):
    warnings = []

    def handler(kind, context, message):
        if kind != QtMsgType.QtDebugMsg and ".qml" in (message + str(context.file or "")):
            warnings.append(message)

    previous = qInstallMessageHandler(handler)
    try:
        for language in ("ko", "en"):
            cockpit, engine, bridge, window = open_scene(app, name, tmp_path / language, language)
            screenshots.play(screenshots.CIRCUIT_SCENES[name]["circuit"], bridge, settle)
            settle(300)
            assert not window.grabWindow().isNull()
            close_scene(engine, bridge)
    finally:
        qInstallMessageHandler(previous)
    assert warnings == []


def test_leaving_the_page_ends_the_check_and_stops_the_test_frames(app, tmp_path):
    cockpit, engine, bridge, window = open_scene(app, "circuit-lamp", tmp_path)
    try:
        screenshots.play(screenshots.CIRCUIT_SCENES["circuit-lamp"]["circuit"], bridge, settle)
        assert cockpit.circuit.active and cockpit._link._test_frame != b""
        window.setProperty("page", screenshots.PAGES.index("drive"))
        settle(300)
        assert not cockpit.circuit.active and cockpit._link._test_frame == b""
        assert bridge.circuit["open"] is False
    finally:
        close_scene(engine, bridge)


def test_closing_the_program_ends_the_check(app, tmp_path):
    cockpit, engine, bridge, window = open_scene(app, "circuit-lamp", tmp_path)
    screenshots.play(screenshots.CIRCUIT_SCENES["circuit-lamp"]["circuit"], bridge, settle)
    assert cockpit.circuit.active
    close_scene(engine, bridge)
    assert not cockpit.circuit.active


def test_the_wheel_stays_neutral_during_the_check_and_held_inputs_are_held_back_after(app, tmp_path):
    from carlink.protocol import NEUTRAL_CONTROLS
    cockpit = screenshots.build_cockpit(screenshots.CIRCUIT_SCENES["circuit-lamp"], tmp_path)
    wheel = cockpit.wheel.backend
    engine, bridge = app_main.build(cockpit, app)
    bridge.start()
    try:
        settle(300)
        wheel.value = screenshots.reading(steer=0x6400, accel=0x5800)   # pedal down at the start of the check
        settle(300)
        controls = cockpit._link.snapshot().controls
        assert controls[2] == 0x5800 and controls[0] == 0x6400   # released before, so it goes through
        bridge.circuitOpen()
        bridge.circuitStart()
        settle(400)
        assert cockpit._link.snapshot().controls == NEUTRAL_CONTROLS
        bridge.circuitLeave()
        settle(300)
        controls = cockpit._link.snapshot().controls
        assert controls[2] == 0 and controls[0] == 0x6400   # accelerator held back until released, steering goes through
        wheel.value = screenshots.reading(steer=0x6400, accel=0)
        settle(200)
        wheel.value = screenshots.reading(steer=0x6400, accel=0x5800)
        settle(200)
        assert cockpit._link.snapshot().controls[2] == 0x5800
    finally:
        close_scene(engine, bridge)
