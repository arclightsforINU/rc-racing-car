"""Driver alerts: one table of conditions, three levels, a tracker that raises, repeats and clears them.

Levels follow the ISO 2575 colour meanings the telltales use: WARNING red (act now, the car is
stopped or stopping), CAUTION amber (act soon), INFO (no action needed). Every view, sound and
the notification history read the same tracker, so an alert means the same thing everywhere.
"""
from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass
from enum import IntEnum
from typing import Callable, Deque, Dict, List, Optional, Tuple

from .car_rules import REAR_STOP_CM, SONAR_FOR_GEAR
from .car_state import CarState, Gear, Status
from .faults import FAULT_KEYS
from .ports import KINDS

HISTORY_SIZE = 200
# A warning that stays active and is not dismissed is announced again after this long.
WARNING_REPEAT_S = 6.0
# A condition must stay clear this long before its alert clears, so a flickering link does not
# raise the same alert again and again (Windows InfoBar guidance: no flashing in and out).
CLEAR_HOLD_S = 1.0
# A camera stream that was live and has been silent this long is reported; a quicker reconnect is not.
CAMERA_LOST_S = 2.0
# A restart of the car is reported this long; the car row of the self-check keeps the count.
RESTART_ALERT_S = 15.0

_log = logging.getLogger(__name__)


class Level(IntEnum):
    INFO = 0
    CAUTION = 1
    WARNING = 2


@dataclass(frozen=True)
class AlertInput:
    """What the conditions may look at. state is None unless the car is answering (or replayed)."""
    live: bool
    running: bool
    wheel_lost: bool
    state: Optional[CarState]
    fault: str = ""                           # carlink.faults key of what is wrong with the link, or ""
    port_kind: str = "other"                  # carlink.ports kind of the port the car is reached through
    speed_fault: str = ""                     # carlink.speed_watch reason, or ""
    restart_age_s: Optional[float] = None     # seconds since the car restarted in this connection, else None
    audio_error: str = ""
    log_error: str = ""
    camera_on: bool = False                   # the camera setting
    camera_lost_s: Optional[float] = None     # seconds a once-live camera stream has been lost, else None


def _bit(bit: Status) -> Callable[[AlertInput], bool]:
    return lambda a: a.state is not None and bit in a.state.status


def _rear_stop(a: AlertInput) -> bool:
    state = a.state
    return (state is not None and state.gear == Gear.R and Status.IGNITION in state.status
            and state.rear_cm is not None and state.rear_cm <= REAR_STOP_CM)


def _fault(key: str) -> Callable[[AlertInput], bool]:
    return lambda a: a.live and a.running and a.fault == key


def _sonar_fault(sonar: str) -> Callable[[AlertInput], bool]:
    """The status bit covers both sonars, and the car measures only the one the gear uses."""
    return lambda a: _bit(Status.SENSOR_FAULT)(a) and SONAR_FOR_GEAR.get(a.state.gear) == sonar


# Alerts whose text depends on the port kind exist once per kind (keys like "no_response.bluetooth").
_LINK_FAULTS = tuple((key, Level.WARNING, _fault(key)) for key, reason in FAULT_KEYS.items()
                     if reason != "signal_lost")
_SIGNAL_LOST = tuple((f"signal_lost.{kind}", Level.WARNING,
                      lambda a, kind=kind: _bit(Status.SIGNAL_LOST)(a) and a.port_kind == kind) for kind in KINDS)

# key, level, condition. Order breaks ties within a level: the first listed shows first.
ALERTS: Tuple[Tuple[str, Level, Callable[[AlertInput], bool]], ...] = (
    *_LINK_FAULTS,
    ("wheel_lost", Level.WARNING, lambda a: a.live and a.running and a.wheel_lost),
    *_SIGNAL_LOST,
    ("emergency_brake", Level.WARNING, _bit(Status.EMERGENCY_BRAKE)),
    ("time_stop", Level.WARNING, _bit(Status.TIME_STOP)),
    ("battery_stop", Level.WARNING, _bit(Status.BATTERY_STOP)),
    ("rear_stop", Level.WARNING, _rear_stop),
    ("time_warning", Level.CAUTION,
     lambda a: _bit(Status.TIME_WARNING)(a) and not _bit(Status.TIME_STOP)(a)),
    ("battery_warning", Level.CAUTION,
     lambda a: _bit(Status.BATTERY_WARNING)(a) and not _bit(Status.BATTERY_STOP)(a)),
    ("sensor_fault.rear", Level.CAUTION, _sonar_fault("rear")),
    ("sensor_fault.front", Level.CAUTION, _sonar_fault("front")),
    ("car_restarted", Level.CAUTION, lambda a: a.live and a.restart_age_s is not None
     and a.restart_age_s <= RESTART_ALERT_S),
    ("speed_stuck", Level.CAUTION, lambda a: a.speed_fault == "speed_stuck"),
    ("speed_noise", Level.CAUTION, lambda a: a.speed_fault == "speed_noise"),
    ("camera_lost", Level.CAUTION,
     lambda a: a.live and a.camera_on and a.camera_lost_s is not None and a.camera_lost_s > CAMERA_LOST_S),
    ("log_error", Level.CAUTION, lambda a: bool(a.log_error)),
    ("school_zone", Level.INFO, _bit(Status.SCHOOL_ZONE)),
    ("audio_off", Level.INFO, lambda a: bool(a.audio_error)),
)
LEVEL_OF: Dict[str, Level] = {key: level for key, level, _ in ALERTS}
_ORDER = {key: index for index, (key, _, _) in enumerate(ALERTS)}


@dataclass(frozen=True)
class Event:
    at: float          # wall-clock seconds (time.time())
    key: str
    level: Level
    raised: bool       # False = cleared


@dataclass(frozen=True)
class Active:
    key: str
    level: Level
    since: float       # wall-clock seconds
    dismissed: bool


@dataclass(frozen=True)
class Update:
    active: Tuple[Active, ...]      # most severe first
    announce: Tuple[Level, ...]     # levels to sound this tick (new alerts and due repeats)


class AlertTracker:
    def __init__(self) -> None:
        self._since: Dict[str, float] = {}
        self._clear_from: Dict[str, float] = {}
        self._dismissed: set = set()
        self._next_repeat: Dict[str, float] = {}
        self.history: Deque[Event] = deque(maxlen=HISTORY_SIZE)

    def update(self, data: AlertInput, now: float, wall: float) -> Update:
        """now: monotonic seconds (timers); wall: time.time() (history stamps)."""
        announce: List[Level] = []
        for key, level, condition in ALERTS:
            if condition(data):
                self._clear_from.pop(key, None)
                if key not in self._since:
                    self._since[key] = wall
                    self.history.append(Event(wall, key, level, True))
                    _log.info("alert raised: %s (%s)", key, level.name.lower())
                    announce.append(level)
                    self._next_repeat[key] = now + WARNING_REPEAT_S
                elif (level == Level.WARNING and key not in self._dismissed
                      and now >= self._next_repeat.get(key, now)):
                    announce.append(level)
                    self._next_repeat[key] = now + WARNING_REPEAT_S
            elif key in self._since:
                started = self._clear_from.setdefault(key, now)
                if now - started >= CLEAR_HOLD_S:
                    self._clear(key, level, wall)
        return Update(self.active(), tuple(level for level in sorted(set(announce), reverse=True)
                                           if level > Level.INFO))

    def _clear(self, key: str, level: Level, wall: float) -> None:
        del self._since[key]
        self._clear_from.pop(key, None)
        self._dismissed.discard(key)
        self._next_repeat.pop(key, None)
        self.history.append(Event(wall, key, level, False))
        _log.info("alert cleared: %s", key)

    def active(self) -> Tuple[Active, ...]:
        found = [Active(key, LEVEL_OF[key], since, key in self._dismissed) for key, since in self._since.items()]
        return tuple(sorted(found, key=lambda a: (-a.level, _ORDER[a.key])))

    def dismiss(self, key: str) -> None:
        """Hides the alert's card and stops its repeats; it stays active (and lit) until it clears."""
        if key in self._since:
            self._dismissed.add(key)

    def reset(self) -> None:
        """Clears everything without history entries, e.g. when switching between live and replay."""
        self._since.clear()
        self._clear_from.clear()
        self._dismissed.clear()
        self._next_repeat.clear()
