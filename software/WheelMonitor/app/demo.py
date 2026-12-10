"""Starts the demo build: the program with a simulated car (software/rc_car_sim, the car's own code
on this computer) and the keyboard as the wheel. Its accounts, settings and run logs are kept apart
from the real program's (carlink.paths.DEMO_FOLDER).

From the WheelMonitor folder: python tools/build_car_sim.py once, then python app/demo.py
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

import main as program
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QGuiApplication, QKeyEvent, QWindow

from carlink import paths
from carlink.sim_car import POT_FULL, SimulatedCar
from wheel.keyboard import ACCEL, BRAKE, STEER_LEFT, STEER_RIGHT, KeyboardBackend, button

POT_STEP = 64
OBSTACLE_STEP_CM = 5


@dataclass(frozen=True)
class Key:
    """One row of the keyboard map. wheel: the keyboard wheel's control held while the key is down.
    world: what it changes around the simulated car, on each press (and on auto-repeat if repeat)."""
    codes: Tuple[int, ...]
    caption: str
    action: str        # strings: demo.key.<action>
    group: str         # strings: demo.group.<group>
    wheel: str = ""
    world: Optional[Callable[[SimulatedCar], None]] = None
    repeat: bool = False


# Driving keys follow driving games (WASD and arrows; Q / E shift down / up); the car's switches
# follow truck simulators (L lights, K high beam, [ ] signals, F hazard, P wiper, H horn).
KEYS: Tuple[Key, ...] = (
    Key((Qt.Key_W, Qt.Key_Up), "W  ↑", "accel", "drive", wheel=ACCEL),
    Key((Qt.Key_S, Qt.Key_Down), "S  ↓", "brake", "drive", wheel=BRAKE),
    Key((Qt.Key_A, Qt.Key_Left), "A  ←", "steerLeft", "drive", wheel=STEER_LEFT),
    Key((Qt.Key_D, Qt.Key_Right), "D  →", "steerRight", "drive", wheel=STEER_RIGHT),
    Key((Qt.Key_Q,), "Q", "gearDown", "drive", wheel=button(1)),
    Key((Qt.Key_E,), "E", "gearUp", "drive", wheel=button(2)),
    Key((Qt.Key_I,), "I", "ignition", "drive", wheel=button(13)),
    Key((Qt.Key_L,), "L", "headlights", "car", wheel=button(3)),
    Key((Qt.Key_K,), "K", "highBeam", "car", wheel="dpad up"),
    Key((Qt.Key_BracketLeft,), "[", "turnLeft", "car", wheel="dpad left"),
    Key((Qt.Key_BracketRight,), "]", "turnRight", "car", wheel="dpad right"),
    Key((Qt.Key_F,), "F", "hazard", "car", wheel=button(5)),
    Key((Qt.Key_P,), "P", "wiper", "car", wheel=button(4)),
    Key((Qt.Key_H,), "H", "horn", "car", wheel=button(6)),
    Key((Qt.Key_V,), "V", "view", "program", wheel=button(7)),
    Key((Qt.Key_N,), "N", "info", "program", wheel=button(8)),
    Key((Qt.Key_Comma,), ",", "previousPage", "program", wheel=button(9)),
    Key((Qt.Key_Period,), ".", "nextPage", "program", wheel=button(10)),
    Key((Qt.Key_X,), "X", "dismiss", "program", wheel=button(11)),
    Key((Qt.Key_M,), "M", "mute", "program", wheel=button(12)),
    Key((Qt.Key_Minus,), "-", "potDown", "world", world=lambda car: car.step("pot", -POT_STEP, 0, POT_FULL), repeat=True),
    Key((Qt.Key_Equal, Qt.Key_Plus), "=", "potUp", "world", world=lambda car: car.step("pot", POT_STEP, 0, POT_FULL),
        repeat=True),
    Key((Qt.Key_T,), "T", "dayNight", "world", world=SimulatedCar.toggle_light),
    Key((Qt.Key_Z,), "Z", "obstacleCloser", "world", world=lambda car: car.move_obstacle(-OBSTACLE_STEP_CM), repeat=True),
    Key((Qt.Key_C,), "C", "obstacleFarther", "world", world=lambda car: car.move_obstacle(OBSTACLE_STEP_CM),
        repeat=True),
)

# With the Korean input source a letter key reports its Hangul letter; the standard two-set layout
# (dubeolsik) puts each on one Latin key.
DUBEOLSIK = dict(zip("ㅂㅈㄷㄱㅅㅛㅕㅑㅐㅔㅁㄴㅇㄹㅎㅗㅓㅏㅣㅋㅌㅊㅍㅠㅜㅡㅃㅉㄸㄲㅆㅒㅖ",
                     "QWERTYUIOPASDFGHJKLZXCVBNMQWERTOP"))
TEXT_INPUTS = ("QQuickTextInput", "QQuickTextEdit")


def key_code(event: QKeyEvent) -> int:
    letter = DUBEOLSIK.get(event.text())
    return ord(letter) if letter else event.key()


class KeyboardDriving(QObject):
    """Application-wide key filter: a mapped key drives the keyboard wheel or changes the simulated
    car's world, and is not passed on, except while a text field has the focus."""

    def __init__(self, keyboard: KeyboardBackend, car: SimulatedCar, keys: Tuple[Key, ...] = KEYS) -> None:
        super().__init__()
        self._keyboard, self._car = keyboard, car
        self._keys = keys
        self._by_code = {code: key for key in keys for code in key.codes}
        # Held keys by the physical key, so a release finds its press whatever text it reports.
        self._down: Dict[object, Key] = {}

    def legend(self) -> List[Dict]:
        return [{"caption": k.caption, "action": k.action, "group": k.group} for k in self._keys]

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.ApplicationDeactivate:
            self._release_all()
            return False
        if kind not in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease) or not isinstance(watched, QWindow):
            return False
        focus = QGuiApplication.focusObject()
        if focus is not None and any(focus.inherits(name) for name in TEXT_INPUTS):
            return False
        # Synthesised events (tests, accessibility tools) carry no native codes; their key code is stable.
        native = (event.nativeVirtualKey(), event.nativeScanCode())
        physical = native if any(native) else key_code(event)
        if kind == QEvent.Type.KeyRelease:
            return self._released(physical, event.isAutoRepeat())
        return self._pressed(physical, event)

    def _pressed(self, physical: object, event: QKeyEvent) -> bool:
        key = self._by_code.get(key_code(event))
        if key is None:
            return False
        if event.isAutoRepeat():
            if key.world is not None and key.repeat:
                key.world(self._car)
            return True
        self._down[physical] = key
        if key.wheel:
            self._keyboard.press(key.wheel)
        if key.world is not None:
            key.world(self._car)
        return True

    def _released(self, physical: object, repeat: bool) -> bool:
        if repeat:
            return physical in self._down
        key = self._down.pop(physical, None)
        if key is None:
            return False
        if key.wheel and key.wheel not in (k.wheel for k in self._down.values()):
            self._keyboard.release(key.wheel)
        return True

    def _release_all(self) -> None:
        for key in self._down.values():
            if key.wheel:
                self._keyboard.release(key.wheel)
        self._down.clear()


def edition() -> program.Edition:
    keyboard, car = KeyboardBackend(), SimulatedCar()
    driving = KeyboardDriving(keyboard, car)
    return program.Edition(
        folder=paths.DEMO_FOLDER, open_wheel=lambda: keyboard, open_port=car.open, list_ports=car.ports,
        demo={"on": True, "keys": driving.legend()}, attach=lambda app: app.installEventFilter(driving))


if __name__ == "__main__":
    sys.exit(program.run(edition()))
