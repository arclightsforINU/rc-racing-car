"""The simulated car of the demo build: the car's own code (software/rc_car) running on this
computer as the program software/rc_car_sim, reached like the car's serial port.

Opening the port starts the program, as plugging in the USB cable resets the UNO; closing it ends
the program. What the car would sense (the pot, the light sensor, the obstacle behind it) is set
through the environment, which outlives each power-on.
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Dict, List, Mapping, Optional

from .ports import ARDUINO

DEVICE = "rc-car-sim"
EXECUTABLE = Path(__file__).with_name("car_sim") / ("rc_car_sim.exe" if sys.platform == "win32" else "rc_car_sim")

# Packets on the program's stdin (sim.cpp): kind, length, payload.
SERIAL_PACKET, ENVIRONMENT_PACKET = 0, 1
MAX_PAYLOAD = 255

POT_FULL = 1023
DAY_LIGHT, NIGHT_LIGHT = 900, 150   # light sensor readings either side of the car's auto-light thresholds (800 / 850)


class SimCarPort:
    """One power-on of the simulated car, used as the link uses a pyserial port opened with timeout=0."""

    def __init__(self, executable: Path, environment: Mapping[str, float]) -> None:
        if not executable.exists():
            raise OSError(f"the simulated car is not built ({executable}): run tools/build_car_sim.py")
        self._process = subprocess.Popen(
            [str(executable)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self._received = bytearray()
        self._lock = threading.Lock()
        threading.Thread(target=self._collect, name="sim-car", daemon=True).start()
        for name, value in environment.items():
            self.set_environment(name, value)

    def _collect(self) -> None:
        stdout = self._process.stdout.fileno()
        while True:
            chunk = os.read(stdout, 4096)
            if not chunk:
                return
            with self._lock:
                self._received += chunk

    def read(self, count: int) -> bytes:
        with self._lock:
            data = bytes(self._received[:count])
            del self._received[:count]
        if not data and self._process.poll() is not None:
            raise OSError("the simulated car stopped")
        return data

    def write(self, data: bytes) -> int:
        for start in range(0, len(data), MAX_PAYLOAD):
            self._send(SERIAL_PACKET, data[start:start + MAX_PAYLOAD])
        return len(data)

    def set_environment(self, name: str, value: float) -> None:
        self._send(ENVIRONMENT_PACKET, f"{name} {value:g}".encode("ascii"))

    def _send(self, kind: int, payload: bytes) -> None:
        self._process.stdin.write(bytes((kind, len(payload))) + payload)
        self._process.stdin.flush()

    def close(self) -> None:
        try:
            self._process.stdin.close()   # the program ends when its stdin closes
            self._process.wait(timeout=1.0)
        except (OSError, subprocess.TimeoutExpired):
            self._process.kill()


class SimulatedCar:
    """The demo build's only port. Keeps what the car senses between power-ons and passes changes
    to the running car."""

    def __init__(self, executable: Path = EXECUTABLE) -> None:
        self._executable = executable
        self.environment: Dict[str, float] = {"pot": POT_FULL, "light": DAY_LIGHT}
        self._port: Optional[SimCarPort] = None

    def ports(self) -> List[Dict]:
        """backend.ports: the simulated car stands where the UNO's USB port would."""
        return [{"device": DEVICE, "description": "RC car (simulated)", "kind": ARDUINO, "notCar": False}]

    def open(self, device: str) -> SimCarPort:
        if device != DEVICE:
            raise OSError(f"{device}: the demo build has only the simulated car ({DEVICE})")
        self._port = SimCarPort(self._executable, self.environment)
        return self._port

    def set(self, name: str, value: float) -> None:
        self.environment[name] = value
        self._send(name, value)

    def step(self, name: str, by: float, low: float, high: float) -> None:
        self.set(name, min(high, max(low, self.environment[name] + by)))

    def toggle_light(self) -> None:
        self.set("light", NIGHT_LIGHT if self.environment["light"] == DAY_LIGHT else DAY_LIGHT)

    def move_obstacle(self, cm: float) -> None:
        """Moves the obstacle behind the car of this power-on (the next one starts it afresh)."""
        self._send("rear_by", cm)

    def _send(self, name: str, value: float) -> None:
        port = self._port
        if port is None:
            return
        try:
            port.set_environment(name, value)
        except OSError:
            self._port = None   # closed or stopped; the link reports it
