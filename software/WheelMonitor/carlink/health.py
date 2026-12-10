"""One self-check row per part of the system, so a fault in either car stage points at its cause.

Each check reads what the program already knows (the frame, the wheel, the settings, the car's
console lines) and returns a Check: state ok / warn / fail / off, a reason key (the UI text is
health.reason.<reason>) and raw text such as an error message or a value. Stage 2 parts the car
says are not fitted are "off", not faults. A reason that depends on how the car is reached is a
carlink.faults key ("no_response.bluetooth").
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, FrozenSet, Iterable, List, NamedTuple, Optional, Tuple

from carcam.snapshot import CONNECTING, ERROR, LIVE, LOST
from wheel import WheelInput

from .car_rules import SONAR_FOR_GEAR
from .car_state import CarState, Limit, Status
from .cockpit import Frame
from .faults import FAULT_KEYS, PORT_REASONS
from .protocol import BANNER_LINE, EXPECTED_SKETCH_VERSION
from .settings import Settings

OK, WARN, FAIL, OFF = "ok", "warn", "fail", "off"
WEAK_LINK_HZ = 16.0   # below 80 % of the car's 20 Hz status rate
# The car prints its banner within a second of the first controls it receives.
BANNER_WAIT_S = 5.0
# The logic supply (the UNO's 5 V rail, which also feeds the LCD, the sonars and the HC-06 module).
# The car measures it against the ATmega328P's internal bandgap reference, which is only specified to
# +/-10 % (datasheet, internal voltage reference), so a reading is a coarse indicator and the
# limits are the real limits lowered by that tolerance: a healthy rail must never read as a fault.
# Real limits: 4.75 V is the lowest VBUS a USB 2.0 device is promised (USB 2.0 specification,
# 7.2.1); 4.5 V is the lowest supply of the ATmega328P's 20 MHz grade (datasheet, speed grades),
# above the 16 MHz used here, and the HC-SR04's 5 V minus 10 %, below which readings and the radio
# become unreliable and a brown-out reset is near.
VCC_TOLERANCE = 0.10
SUPPLY_OK_MV = round(4750 * (1 - VCC_TOLERANCE))
SUPPLY_FAIL_MV = round(4500 * (1 - VCC_TOLERANCE))

# The car's console vocabulary (rc_car prints these at boot, on link-up and when a state changes).
_CONSOLE_FACTS = (
    ("reset", re.compile(r"reset: (.+)")),
    ("lcd", re.compile(r"lcd: (.+)")),
    ("rear_sonar", re.compile(r"rear sonar: (.+)")),
    ("front_sonar", re.compile(r"front sonar: (.+)")),
    ("vcc", re.compile(r"vcc: (\d+) mV")),
)
_RESET_REASONS = {"brown-out": "reset_brown_out", "watchdog": "reset_watchdog"}
_ADDRESS = r"(?P<addr>0x[0-9A-Fa-f]+)"
# First match wins; the text of the row is the address it names, if any.
_LCD_STATES = (
    (re.compile(_ADDRESS + " no answer"), FAIL, "lcd_no_answer"),
    (re.compile(r"none \(" + _ADDRESS + r" answers\)"), WARN, "lcd_other_address"),
    (re.compile(r"none \(no I2C device\)"), WARN, "lcd_missing"),
    (re.compile(r"i2c timeout, off"), WARN, "lcd_timeout"),
    (re.compile(r"(?P<addr>.*)"), OK, "lcd_ok"),
)
# First threshold the supply is below wins.
_SUPPLY_LEVELS = ((SUPPLY_FAIL_MV, FAIL, "supply_low"), (SUPPLY_OK_MV, WARN, "supply_weak"))


@dataclass(frozen=True)
class Check:
    key: str
    state: str
    reason: str
    text: str = ""


class Facts(NamedTuple):
    frame: Frame
    wheel: WheelInput
    settings: Settings
    face: Tuple[bool, str]       # (available, why not)
    audio_error: str
    log_error: str
    log_name: str
    console: "Console"
    webcam_error: str = ""       # why the webcam could not be opened the last time, or ""


class Console:
    """What the car's console lines said: the newest value of each fact and every value seen."""

    def __init__(self, lines: Iterable[str]) -> None:
        self._latest: Dict[str, str] = {}
        self._seen: Dict[str, set] = {}
        for line in lines:
            for key, pattern in _CONSOLE_FACTS:
                match = pattern.fullmatch(line)
                if match:
                    self._latest[key] = match.group(1)
                    self._seen.setdefault(key, set()).add(match.group(1))

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        return self._latest.get(key, default)

    def seen(self, key: str) -> FrozenSet[str]:
        return frozenset(self._seen.get(key, ()))


def _car(f: Facts) -> Optional[CarState]:
    """The live car's state, or None (not answering, or a replay is shown)."""
    return f.frame.state if f.frame.live else None


def wheel(f: Facts) -> Tuple[str, str, str]:
    if f.wheel.problem():
        return WARN, "wheel_problem", f.wheel.problem()
    if f.frame.reading is None:
        return FAIL, "no_wheel", ""
    return OK, "wheel_ok", f.wheel.device.name if f.wheel.device else ""


def port(f: Facts) -> Tuple[str, str, str]:
    link = f.frame.link
    if FAULT_KEYS.get(f.frame.fault) in PORT_REASONS:
        return FAIL, f.frame.fault, link.error
    if not link.running:
        return OFF, "not_connected", ""
    return OK, "port_open", link.device


def link(f: Facts) -> Tuple[str, str, str]:
    link = f.frame.link
    if not link.running:
        return OFF, "not_connected", ""
    if FAULT_KEYS.get(f.frame.fault) in PORT_REASONS:
        return OFF, "no_port", ""
    if f.frame.fault:
        return FAIL, f.frame.fault, ""
    rate = f"{link.rx_hz:.0f} Hz"
    return (WARN, "weak_link", rate) if link.rx_hz < WEAK_LINK_HZ else (OK, "link_ok", rate)


def _old_sketch(f: Facts, state: CarState) -> Optional[Tuple[str, str, str]]:
    return (WARN, "old_sketch", "") if state.limit == Limit.NOT_REPORTED else None


def _restarted(f: Facts, state: CarState) -> Optional[Tuple[str, str, str]]:
    restarts = f.frame.link.car_restarts
    return (WARN, "car_restarted", f"{restarts}x") if restarts else None


def _reset_cause(f: Facts, state: CarState) -> Optional[Tuple[str, str, str]]:
    reason = _RESET_REASONS.get(f.console.get("reset", ""))
    return (WARN, reason, "") if reason else None


def _other_sketch(f: Facts, state: CarState) -> Optional[Tuple[str, str, str]]:
    version = f.frame.link.sketch_version
    if not version or version == EXPECTED_SKETCH_VERSION:
        return None
    return WARN, "sketch_mismatch", f"{version} != {EXPECTED_SKETCH_VERSION}"


def _no_banner(f: Facts, state: CarState) -> Optional[Tuple[str, str, str]]:
    link = f.frame.link
    waited = link.first_frame_at is not None and link.now - link.first_frame_at > BANNER_WAIT_S
    return (WARN, "no_banner", "") if waited and not link.sketch_version else None


# First rule that finds something wins.
_CAR_RULES = (_old_sketch, _restarted, _reset_cause, _other_sketch, _no_banner)


def car(f: Facts) -> Tuple[str, str, str]:
    state = _car(f)
    if state is None:
        return OFF, "no_car", ""
    found = (rule(f, state) for rule in _CAR_RULES)
    return next((result for result in found if result), (OK, "car_ok", f.frame.link.sketch_version))


def supply(f: Facts) -> Tuple[str, str, str]:
    if _car(f) is None:
        return OFF, "no_car", ""
    said = f.console.get("vcc")
    if said is None:
        return OFF, "supply_unknown", ""
    millivolts = int(said)
    state, reason = next(((state, reason) for below, state, reason in _SUPPLY_LEVELS if millivolts < below),
                         (OK, "supply_ok"))
    return state, reason, f"{millivolts / 1000:.2f} V"


def lcd(f: Facts) -> Tuple[str, str, str]:
    if _car(f) is None:
        return OFF, "no_car", ""
    seen = f.console.get("lcd")
    if seen is None:
        return OFF, "lcd_unknown", ""
    for pattern, state, reason in _LCD_STATES:
        match = pattern.fullmatch(seen)
        if match:
            return state, reason, match.groupdict().get("addr") or ""


def _sonar(f: Facts, key: str, sonar: str, fitted: Callable[[CarState], bool], not_fitted: str,
           reading: Callable[[CarState], Optional[int]]) -> Tuple[str, str, str]:
    state = _car(f)
    if state is None:
        return OFF, "no_car", ""
    if not fitted(state):
        return OFF, not_fitted, ""
    # The status bit covers both sonars but is set only for the one the gear uses, and it reaches us in
    # every frame; the console line can be damaged on a radio link, so the bit is read first.
    in_use_and_failing = SONAR_FOR_GEAR.get(state.gear) == sonar and Status.SENSOR_FAULT in state.status
    if in_use_and_failing or f.console.get(key) == "no echo":
        return FAIL, "sonar_no_echo", ""
    # The car forgets a fault once the sensor is out of use, so a loose wire would look fine again.
    if "no echo" in f.console.seen(key):
        return WARN, "sonar_fault_seen", ""
    value = reading(state)
    return OK, "sonar_ok", "" if value is None else f"{value} cm"


def rear_sonar(f: Facts) -> Tuple[str, str, str]:
    return _sonar(f, "rear_sonar", "rear", lambda s: True, "", lambda s: s.rear_cm)


def front_sonar(f: Facts) -> Tuple[str, str, str]:
    return _sonar(f, "front_sonar", "front", lambda s: s.has_front_sonar, "front_not_fitted", lambda s: s.front_cm)


def wheel_speed(f: Facts) -> Tuple[str, str, str]:
    state = _car(f)
    if state is None:
        return OFF, "no_car", ""
    if not state.has_wheel_speed:
        return OFF, "speed_not_fitted", ""
    if f.frame.speed_fault:
        return WARN, f.frame.speed_fault, f"{state.speed_cm_s} cm/s"
    return OK, "speed_ok", f"{state.speed_cm_s} cm/s"


_CAMERA = {LIVE: (OK, "camera_live"), CONNECTING: (WARN, "camera_connecting"), LOST: (FAIL, "camera_lost"),
           ERROR: (FAIL, "camera_error")}


def camera(f: Facts) -> Tuple[str, str, str]:
    if not f.settings.camera:
        return OFF, "camera_off", ""
    snapshot = f.frame.camera
    state, reason = _CAMERA.get(snapshot.state, (OFF, "camera_off"))
    text = snapshot.error if state == FAIL else "" if snapshot.fps is None else f"{snapshot.fps:.0f} fps"
    return state, reason, text


def face(f: Facts) -> Tuple[str, str, str]:
    available, why = f.face
    if not available:
        return WARN, "face_unavailable", why
    return (WARN, "face_webcam", f.webcam_error) if f.webcam_error else (OK, "face_ok", "")


def sound(f: Facts) -> Tuple[str, str, str]:
    return (WARN, "sound_off", f.audio_error) if f.audio_error else (OK, "sound_ok", "")


def log(f: Facts) -> Tuple[str, str, str]:
    if f.log_error:
        return FAIL, "log_error", f.log_error
    if not f.log_name:
        return OFF, "not_connected", ""
    link = f.frame.link
    if link.rx_frames == 0:
        return OFF, "log_waiting", ""
    return (WARN, "log_stopped", f.log_name) if link.no_response else (OK, "log_ok", f.log_name)


CHECKS = (("wheel", wheel), ("port", port), ("link", link), ("car", car), ("supply", supply), ("lcd", lcd),
          ("rear_sonar", rear_sonar), ("front_sonar", front_sonar), ("wheel_speed", wheel_speed),
          ("camera", camera), ("face", face), ("sound", sound), ("log", log))


def run_checks(facts: Facts) -> List[Check]:
    return [Check(key, *check(facts)) for key, check in CHECKS]
