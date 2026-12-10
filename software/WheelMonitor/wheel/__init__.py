"""Racing-wheel input with one interface on every platform.

open_backend() chooses the platform reader; WheelInput picks a device, re-lists devices while
none is readable and reports a device that stops answering. Nothing outside this package
imports a platform module.
"""
from __future__ import annotations

import importlib
import sys
import time
from typing import Callable, List, Optional, Protocol, Tuple

from .reading import BUTTON_COUNT, CENTRE, CENTRED, FULL, WheelDevice, WheelReading

__all__ = ["BUTTON_COUNT", "CENTRE", "CENTRED", "FULL", "WheelBackend", "WheelDevice",
           "WheelInput", "WheelReading", "open_backend"]

RELIST_INTERVAL_S = 1.5
AUTO = ""  # device choice meaning "the first device listed"

_BACKENDS = {"win32": ("wheel.windows", "WinmmBackend"), "darwin": ("wheel.macos", "MacBackend")}


class WheelBackend(Protocol):
    label: str

    def devices(self) -> List[WheelDevice]: ...
    def read(self, device_id: int) -> Optional[WheelReading]: ...
    def problem(self) -> str: ...
    def close(self) -> None: ...


class NoBackend:
    """Platforms without a wheel reader: lists nothing and says why."""
    label = "-"

    def devices(self) -> List[WheelDevice]:
        return []

    def read(self, device_id: int) -> Optional[WheelReading]:
        return None

    def problem(self) -> str:
        return f"no wheel reader for {sys.platform}"

    def close(self) -> None:
        pass


def open_backend() -> WheelBackend:
    entry = _BACKENDS.get(sys.platform)
    if entry is None:
        return NoBackend()
    module, name = entry
    return getattr(importlib.import_module(module), name)()


class WheelInput:
    """choice is a device name, or AUTO for the first device listed."""

    def __init__(self, backend: WheelBackend, choice: str = AUTO,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.backend = backend
        self.choice = choice
        self._clock = clock
        self.devices: Tuple[WheelDevice, ...] = ()
        self.device: Optional[WheelDevice] = None
        self.reading: Optional[WheelReading] = None
        self._relist_at = 0.0

    def choose(self, choice: str) -> None:
        self.choice = choice
        self.relist()

    def relist(self) -> None:
        self.devices = tuple(self.backend.devices())
        self.device = self._pick()
        self._relist_at = self._clock() + RELIST_INTERVAL_S

    def _pick(self) -> Optional[WheelDevice]:
        if self.choice == AUTO:
            return self.devices[0] if self.devices else None
        return next((device for device in self.devices if device.name == self.choice), None)

    def poll(self) -> Optional[WheelReading]:
        """Reads the chosen device; while there is none, re-lists every RELIST_INTERVAL_S."""
        if self.device is None and self._clock() >= self._relist_at:
            self.relist()
        reading = self.backend.read(self.device.id) if self.device is not None else None
        if reading is None and self.device is not None:
            self.device = None
            self._relist_at = self._clock() + RELIST_INTERVAL_S
        self.reading = reading
        return reading

    def problem(self) -> str:
        return self.backend.problem()

    def close(self) -> None:
        self.backend.close()
