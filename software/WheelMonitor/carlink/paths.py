"""The folder under the user's home where the program keeps its settings, accounts, logs and reports.

The entry point names it once, before anything reads or writes there: the demo build keeps its own
folder, so a virtual car's runs and accounts never mix with the real car's.
"""
from __future__ import annotations

from pathlib import Path

PROGRAM_FOLDER = "WheelMonitor"
DEMO_FOLDER = "WheelMonitor-demo"

_folder = PROGRAM_FOLDER


def use(folder: str) -> None:
    global _folder
    _folder = folder


def data_dir() -> Path:
    return Path.home() / _folder
