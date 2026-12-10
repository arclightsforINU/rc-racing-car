"""User settings, kept as JSON in the program's folder under the user's home.

A file that cannot be read or holds a bad value is not overwritten on load: the program starts
with the defaults for what it could not use and says so, and the file is rewritten only when
the user changes a setting.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any, Dict, List, Tuple

from . import paths

LANGUAGES = ("ko", "en")
THEMES = ("dark", "light", "headlights")  # "headlights": dark while the car's headlights are on
DRIVE_SOUNDS = ("electric", "electric_soft", "engine", "off")  # carlink.sound.DRIVE_SOUNDS has the sounds of each


@dataclass(frozen=True)
class Settings:
    language: str = "ko"
    theme: str = "dark"
    volume: int = 80           # master, percent; alerts follow it and cannot be silenced alone
    drive_sound: str = "electric"  # what the car sounds like while driving
    drive_volume: int = 100   # percent of the master volume, for the drive sound of any kind
    touch_sounds: bool = True  # click feedback for taps, toggles and pages
    wheel: str = ""            # device name; "" = the first device listed
    port: str = ""             # serial device; "" = none chosen yet
    interval_ms: int = 20
    camera: bool = False       # stage 2 ESP32-CAM: show, record and control its video
    camera_host: str = "192.168.4.1"  # the camera's own Wi-Fi access point (RC-CAM)
    camera_greeting: bool = True  # greet enrolled people the car camera sees while parked
    fullscreen: bool = False
    log_folder: str = ""       # run logs and their video; "" = logs/ in the program's folder


# Each setting's rule; a value that fails it is replaced by the default.
_RULES = {
    "language": lambda v: v in LANGUAGES,
    "theme": lambda v: v in THEMES,
    "volume": lambda v: isinstance(v, int) and 0 <= v <= 100,
    "drive_sound": lambda v: v in DRIVE_SOUNDS,
    "drive_volume": lambda v: isinstance(v, int) and 0 <= v <= 100,
    "touch_sounds": lambda v: isinstance(v, bool),
    "wheel": lambda v: isinstance(v, str),
    "port": lambda v: isinstance(v, str),
    "interval_ms": lambda v: isinstance(v, int) and 5 <= v <= 100,
    "camera": lambda v: isinstance(v, bool),
    "camera_host": lambda v: isinstance(v, str) and 0 < len(v) <= 253,
    "camera_greeting": lambda v: isinstance(v, bool),
    "fullscreen": lambda v: isinstance(v, bool),
    "log_folder": lambda v: isinstance(v, str),
}
assert set(_RULES) == {f.name for f in fields(Settings)}


def default_path() -> Path:
    return paths.data_dir() / "settings.json"


def valid(name: str, value: Any) -> bool:
    # bool is an int in Python; numeric settings must not accept True/False.
    if isinstance(value, bool) and not isinstance(getattr(Settings, name), bool):
        return False
    return _RULES[name](value)


def load(path: Path) -> Tuple[Settings, List[str]]:
    """Returns the settings and the problems met (empty when the file was fine or absent)."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Settings(), []
    except (OSError, ValueError) as error:
        return Settings(), [f"{path.name}: {error}"]
    if not isinstance(raw, dict):
        return Settings(), [f"{path.name}: not a JSON object"]
    values: Dict[str, Any] = {}
    problems = []
    for field in fields(Settings):
        if field.name not in raw:
            continue
        value = raw[field.name]
        if valid(field.name, value):
            values[field.name] = value
        else:
            problems.append(f"{field.name}={value!r}")
    return Settings(**values), problems


def save(settings: Settings, path: Path) -> str:
    """Writes atomically; returns the error text, empty on success."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(asdict(settings), ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(path)
        return ""
    except OSError as error:
        return str(error)


def changed(settings: Settings, name: str, value: Any) -> Settings:
    """Raises ValueError for an unknown setting or a value its rule rejects."""
    if name not in _RULES or not valid(name, value):
        raise ValueError(f"invalid setting {name}={value!r}")
    return replace(settings, **{name: value})
