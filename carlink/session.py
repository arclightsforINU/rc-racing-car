"""Glue shared by both platform UIs: link + sound + CSV log + the two PC-side wheel buttons.

The UI reads the wheel, calls update() on every timer tick with the five control values and
draws what the returned snapshot and build_view() say.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, Optional, Sequence

from .link import CONTROL_TIMEOUT_S, Link, LinkSnapshot, open_serial
from .logger import CsvLogger, default_log_dir
from .sound import Audio, SoundPlanner, open_audio

HORN_BUTTON = 6
DASHBOARD_BUTTON = 7


def button_mask(number: int) -> int:
    """Wheel button numbers are 1-based; button n is bit n-1 of the buttons value."""
    return 1 << (number - 1)


class Session:
    def __init__(
        self,
        audio: Audio,
        audio_error: str = "",
        log_dir: Optional[Path] = None,
        open_port: Callable[[str, int], object] = open_serial,
        clock: Callable[[], float] = time.monotonic,
        control_timeout_s: float = CONTROL_TIMEOUT_S,
    ) -> None:
        self.audio_error = audio_error
        self.show_dashboard = False
        self._planner = SoundPlanner(audio)
        self._log_dir = default_log_dir() if log_dir is None else log_dir
        self._logger: Optional[CsvLogger] = None
        self._link = Link(open_port=open_port, clock=clock, on_status=self._log_status,
                          control_timeout_s=control_timeout_s)
        self._dashboard_button_was_down = False

    @classmethod
    def create(cls, log_dir: Optional[Path] = None) -> "Session":
        audio, audio_error = open_audio()
        return cls(audio, audio_error, log_dir)

    @property
    def log_error(self) -> str:
        return self._logger.error if self._logger else ""

    def connect(self, device: str, baud: int, interval_s: float) -> None:
        """Raises what Link.connect raises; a failed connect leaves the previous run's log closed."""
        self._close_log()
        self._logger = CsvLogger(self._log_dir)
        self._link.connect(device, baud, interval_s)

    def disconnect(self) -> None:
        self._link.disconnect()
        self._close_log()

    def toggle_dashboard(self) -> None:
        self.show_dashboard = not self.show_dashboard

    def update(self, controls: Optional[Sequence[int]]) -> LinkSnapshot:
        """Called on every UI tick with the wheel reading (steering, brake, accel, buttons, dpad),
        or None when no wheel could be read. A lost wheel sends neutral controls to the car and
        presses no PC-side button."""
        if controls is None:
            self._link.drop_controls()
        else:
            self._link.send(controls)
        snapshot = self._link.snapshot()
        buttons = snapshot.controls[3]
        self._track_dashboard_button(bool(buttons & button_mask(DASHBOARD_BUTTON)))
        self._planner.update(
            snapshot.live_state, snapshot.no_response, bool(buttons & button_mask(HORN_BUTTON)), snapshot.now)
        return snapshot

    def snapshot(self) -> LinkSnapshot:
        return self._link.snapshot()

    def close(self) -> None:
        self.disconnect()
        self._planner.close()

    def _track_dashboard_button(self, down: bool) -> None:
        if down and not self._dashboard_button_was_down:
            self.toggle_dashboard()
        self._dashboard_button_was_down = down

    def _log_status(self, state) -> None:
        logger = self._logger
        if logger is not None:
            logger.write(state)

    def _close_log(self) -> None:
        if self._logger is not None:
            self._logger.close()
            self._logger = None
