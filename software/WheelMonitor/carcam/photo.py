"""Saving the picture on screen."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable


def default_photo_dir() -> Path:
    return Path.home() / "WheelMonitor" / "photos"


def save_photo(jpeg: bytes, directory: Path, now: Callable[[], datetime] = datetime.now) -> Path:
    """Writes the JPEG as <timestamp>.jpg and returns its path. Raises OSError; never overwrites."""
    stamp = now()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{stamp:%Y%m%d_%H%M%S}_{stamp.microsecond // 1000:03d}.jpg"
    with path.open("xb") as file:
        file.write(jpeg)
    return path
