"""Run logs read back (carlink.logger writes them) and a player that walks through one.

The player yields the same CarState values the live link does, so every view works on a
replay unchanged; views mark replayed data as such.
"""
from __future__ import annotations

import bisect
import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from .car_state import CarState, Gear, HeadlightMode, Limit, Status
from .logger import COLUMNS, RUN_FILE

PLAYBACK_SPEEDS = (0.5, 1.0, 2.0, 4.0)


class RunError(ValueError):
    """A file that is not a run log of this format."""


@dataclass(frozen=True)
class Sample:
    t: float  # seconds since the run's first row
    state: CarState
    controls: Tuple[int, ...]


@dataclass(frozen=True)
class Run:
    path: Path
    started: datetime
    samples: Tuple[Sample, ...]

    @property
    def duration_s(self) -> float:
        return self.samples[-1].t if self.samples else 0.0


def _optional(cell: str) -> Optional[int]:
    return None if cell == "" else int(cell)


def _flag(cell: str) -> bool:
    if cell not in ("0", "1"):
        raise ValueError(f"not 0 or 1: {cell!r}")
    return cell == "1"


def _sample(row: dict, started: datetime) -> Sample:
    stamp = datetime.fromisoformat(row["time"])
    state = CarState(
        seq=int(row["seq"]), gear=Gear[row["gear"]], status=Status(int(row["status"], 16)),
        wiper=int(row["wiper"]), output=int(row["output"]), steering=int(row["steering"]),
        face=int(row["face"]), speed_cm_s=int(row["speed_cm_s"]), front_cm=_optional(row["front_cm"]),
        rear_cm=_optional(row["rear_cm"]), battery_mv=_optional(row["battery_mv"]),
        run_time_s=int(row["run_time_s"]), limit=Limit[row["limit"]],
        headlight_mode=HeadlightMode[row["headlight_mode"]], has_front_sonar=_flag(row["front_sonar"]),
        has_wheel_speed=_flag(row["wheel_speed"]))
    controls = tuple(int(row[c]) for c in COLUMNS if c.startswith("tx_"))
    return Sample((stamp - started).total_seconds(), state, controls)


def read_run(path: Path) -> Run:
    """Raises RunError for a file with another header or a malformed row, OSError if unreadable."""
    with Path(path).open(newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        header = next(reader, None)
        if header is None or tuple(header) != COLUMNS:
            raise RunError(f"{Path(path).name}: not a run log of this program")
        samples: List[Sample] = []
        started: Optional[datetime] = None
        for number, cells in enumerate(reader, start=2):
            try:
                row = dict(zip(COLUMNS, cells, strict=True))
                started = started or datetime.fromisoformat(row["time"])
                samples.append(_sample(row, started))
            except (KeyError, ValueError) as error:
                raise RunError(f"{Path(path).name} line {number}: {error}") from None
    if started is None:
        raise RunError(f"{Path(path).name}: no rows")
    return Run(Path(path), started, tuple(samples))


def list_runs(directory: Path) -> List[Path]:
    """Newest first (file names carry the start time)."""
    return sorted((p for p in Path(directory).glob("run_*.csv") if RUN_FILE.fullmatch(p.name)), reverse=True)


class Player:
    def __init__(self, run: Run) -> None:
        self.run = run
        self._times = [sample.t for sample in run.samples]
        self.position = 0.0
        self.playing = False
        self.speed = 1.0

    def advance(self, seconds: float) -> None:
        """Moves the position by `seconds` of wall time while playing; stops at the end."""
        if not self.playing:
            return
        self.seek(self.position + seconds * self.speed)
        if self.position >= self.run.duration_s:
            self.playing = False

    def seek(self, position: float) -> None:
        self.position = min(max(position, 0.0), self.run.duration_s)

    def sample(self) -> Sample:
        """The last sample at or before the position."""
        index = max(bisect.bisect_right(self._times, self.position) - 1, 0)
        return self.run.samples[index]
