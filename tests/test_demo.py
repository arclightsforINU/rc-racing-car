"""The demo build end to end: keys in the real window drive the simulated car."""
import shutil
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtQuick")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from ui_helpers import WARNINGS, RecordingAudio, application, settle, settle_until  # noqa: E402  (puts app/ on the path)

import demo  # noqa: E402
import main as app_main  # noqa: E402
from carlink.cockpit import Cockpit  # noqa: E402
from carlink.sim_car import DEVICE, SimulatedCar  # noqa: E402
from helpers import needs_sketch  # noqa: E402
from wheel import WheelInput  # noqa: E402
from wheel.keyboard import KeyboardBackend  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_car_sim  # noqa: E402

pytestmark = [needs_sketch, pytest.mark.skipif(not any(shutil.which(c) for c in ("c++", "g++", "clang++")),
                                               reason="no C++ compiler")]
PIN = "2468"


@pytest.fixture(scope="module")
def executable(tmp_path_factory):
    out = tmp_path_factory.mktemp("sim")
    assert build_car_sim.build(out) == 0
    return out / build_car_sim.EXECUTABLE


@pytest.fixture
def demo_window(executable, tmp_path):
    app = application()
    WARNINGS.clear()
    keyboard, car = KeyboardBackend(), SimulatedCar(executable)
    driving = demo.KeyboardDriving(keyboard, car)
    cockpit = Cockpit(WheelInput(keyboard), RecordingAudio(), "", tmp_path / "settings.json", tmp_path / "logs",
                      open_port=car.open, users_path=tmp_path / "users.json", photo_dir=tmp_path / "photos")
    cockpit.add_user("Jinseong", "admin", 0, PIN)
    cockpit.set_setting("port", DEVICE)
    engine, bridge = app_main.build(cockpit, app, list_ports=car.ports, demo={"on": True, "keys": driving.legend()})
    app.installEventFilter(driving)
    window = engine.rootObjects()[0]
    window.requestActivate()     # shortcuts such as F1 go to the active window only
    bridge.start()
    settle(300)
    yield window, bridge, cockpit
    app.removeEventFilter(driving)
    bridge.close()
    engine.deleteLater()
    settle(50)
    assert WARNINGS == []


def test_holding_the_brake_and_pressing_i_switches_the_simulated_cars_ignition_on(demo_window):
    window, bridge, cockpit = demo_window
    cockpit.sign_in_pin(cockpit.users[0].id, PIN)
    bridge.connectCar()
    assert settle_until(lambda: bridge.car["present"] and bridge.car["limit"] not in ("", "arming"), 10000)
    QTest.keyPress(window, Qt.Key_S)
    assert settle_until(lambda: bridge.wheel["brakePct"] >= 99, 3000)
    QTest.keyClick(window, Qt.Key_I)
    assert settle_until(lambda: bridge.car["ignition"] is True, 3000)
    QTest.keyRelease(window, Qt.Key_S)


def test_f1_shows_the_keyboard_map_and_the_badge_says_demo(demo_window):
    window, bridge, cockpit = demo_window
    texts = lambda: " ".join(str(i.property("text")) for i in _texts(window.contentItem()))  # noqa: E731
    assert bridge.strings["demo.badge"] in texts()
    QTest.keyClick(window, Qt.Key_F1)
    settle(400)
    assert bridge.strings["demo.key.accel"] in texts()


def _texts(item):
    for child in item.childItems():
        if child.isVisible():
            if child.metaObject().className() == "QQuickText":
                yield child
            yield from _texts(child)
