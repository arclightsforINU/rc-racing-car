"""Loads the real window on every page of every scripted scene and fails on any QML warning:
a binding to a missing key or a type error only shows up as a warning at run time."""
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

SETTLE_MS = 250


@pytest.fixture(scope="module")
def app():
    QQuickStyle.setStyle("Basic")
    application = QGuiApplication.instance() or QGuiApplication([])
    app_main.load_fonts()
    yield application


def find_item(item, name):
    """Loader-made items are visual children only, so QObject.findChild does not reach them."""
    if item.objectName() == name:
        return item
    return next(filter(None, (find_item(child, name) for child in item.childItems())), None)


def settle(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.mark.parametrize("scene", list(screenshots.SCENES))
def test_every_page_renders_without_qml_warnings(app, scene, tmp_path):
    warnings = []

    def handler(kind, context, message):
        if kind != QtMsgType.QtDebugMsg and ".qml" in (message + str(context.file or "")):
            warnings.append(message)

    previous = qInstallMessageHandler(handler)
    try:
        cockpit = screenshots.build_cockpit(screenshots.SCENES[scene], tmp_path)
        engine, bridge = app_main.build(cockpit, app)
        window = engine.rootObjects()[0]
        bridge.start()
        settle(SETTLE_MS)
        for index in range(len(screenshots.PAGES)):
            window.setProperty("page", index)
            settle(SETTLE_MS)
            assert not window.grabWindow().isNull()
        bridge.close()
        engine.deleteLater()
        settle(20)
    finally:
        qInstallMessageHandler(previous)
    assert warnings == []


def test_the_info_button_steps_the_drive_view_from_any_page(app, tmp_path):
    cockpit = screenshots.build_cockpit(screenshots.SCENES["parked"], tmp_path)
    engine, bridge = app_main.build(cockpit, app)
    window = engine.rootObjects()[0]
    try:
        window.setProperty("page", screenshots.PAGES.index("wheel"))
        settle(SETTLE_MS)
        bridge.infoPressed.emit()
        window.setProperty("page", screenshots.PAGES.index("drive"))
        settle(SETTLE_MS)
        assert find_item(window.contentItem(), "driveInfo").property("view") == 1
    finally:
        bridge.close()
        engine.deleteLater()
        settle(20)
