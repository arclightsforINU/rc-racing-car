"""One CSV file per run (per connect) with a timestamped row for every status frame."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from .car_state import CarState

COLUMNS = ("time", "seq", "gear", "status", "flags", "wiper", "output", "steering", "face",
           "speed_cm_s", "front_cm", "rear_cm", "battery_mv", "run_time_s")


def default_log_dir() -> Path:
    return Path.home() / "WheelMonitor" / "logs"


def _cell(value: Optional[int]) -> object:
    return "" if value is None else value


class CsvLogger:
    """The file is created on the first row, so a run without frames leaves nothing behind.

    write() never raises: a failure stops logging and is reported through `error`.
    """

    def __init__(self, directory: Path, now: Callable[[], datetime] = datetime.now) -> None:
        self._directory = Path(directory)
        self._now = now
        self._file = None
        self._writer = None
        self.error = ""
        self.path: Optional[Path] = None

    def write(self, state: CarState) -> None:
        if self.error:
            return
        try:
            self._write_row(state)
        except OSError as error:
            self.error = str(error)
            self.close()

    def _write_row(self, state: CarState) -> None:
        stamp = self._now()
        if self._writer is None:
            self._open(stamp)
        flags = "|".join(bit.name for bit in type(state.status) if bit in state.status)
        self._writer.writerow((
            stamp.isoformat(timespec="milliseconds"), state.seq, state.gear.name,
            f"0x{int(state.status):04X}", flags, state.wiper, state.output, state.steering,
            state.face, state.speed_cm_s, _cell(state.front_cm), _cell(state.rear_cm),
            _cell(state.battery_mv), state.run_time_s))
        self._file.flush()

    def _open(self, stamp: datetime) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        self.path = self._directory / f"run_{stamp:%Y%m%d_%H%M%S}.csv"
        # "x" refuses to overwrite an earlier run that started in the same second.
        self._file = self.path.open("x", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        self._writer.writerow(COLUMNS)

    def close(self) -> None:
        file, self._file, self._writer = self._file, None, None
        if file is not None:
            file.close()
