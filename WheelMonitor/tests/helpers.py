"""Test-side builders. They encode frames independently of carlink.protocol on purpose."""
import struct
import time
from functools import reduce
from pathlib import Path

import pytest

from carlink.car_state import CarState, Gear, Status

# The car sketch sits beside this repository in the team folder; a clone of this repository alone has none,
# so the tests that compare against it skip there.
SKETCH = Path(__file__).resolve().parents[2] / "rc_car"
needs_sketch = pytest.mark.skipif(not SKETCH.is_dir(), reason="car sketch not next to this repository")


def sketch_text(name):
    return (SKETCH / name).read_text(encoding="utf-8")

STAGE1_DEFAULTS = dict(
    seq=1, gear=1, status=0, wiper=0, output=0, steering=0, face=1,
    speed=0, front=0xFFFF, rear=0xFFFF, battery=0, detail=0, run_time=0,
)


def status_frame(**overrides) -> bytes:
    f = dict(STAGE1_DEFAULTS, **overrides)
    body = struct.pack("<BBHBbbBHHHHBH", f["seq"], f["gear"], f["status"], f["wiper"],
                       f["output"], f["steering"], f["face"], f["speed"], f["front"],
                       f["rear"], f["battery"], f["detail"], f["run_time"])
    check = reduce(lambda a, b: a ^ b, body, 0)
    return b"\xA5\x5A" + body + bytes([check]) + b"\x5A\xA5"


def make_state(**overrides) -> CarState:
    fields = dict(
        seq=1, gear=Gear.P, status=Status(0), wiper=0, output=0, steering=0, face=1,
        speed_cm_s=0, front_cm=None, rear_cm=None, battery_mv=None, run_time_s=0)
    fields.update(overrides)
    return CarState(**fields)


class FakeClock:
    def __init__(self, now=100.0):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class FakePort:
    """A serial port double: bytes written land in `written`, `incoming` is what the car sent."""

    def __init__(self):
        self.written = []
        self.incoming = bytearray()
        self.closed = False
        self.write_error = None
        self.read_error = None

    def read(self, count):
        if self.read_error:
            raise self.read_error
        data = bytes(self.incoming[:count])
        del self.incoming[:count]
        return data

    def write(self, data):
        if self.write_error:
            raise self.write_error
        self.written.append(bytes(data))
        return len(data)

    def close(self):
        self.closed = True


def wait_for(predicate, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return False
