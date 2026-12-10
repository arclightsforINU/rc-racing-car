"""A serial port double that answers like the car's circuit check: it follows test frames (AA 57 ...) for
as long as they keep coming and prints "#test:" and "#sense:" console lines between status frames.
Frames are decoded here independently of carlink.protocol."""
import time
from typing import Callable, Dict, Optional

from helpers import status_frame

TEST_FRAME_SIZE = 14
LINK_TIMEOUT_S = 0.3          # the car follows the latest test frame this long (LINK_TIMEOUT_MS)
SENSE_PERIOD_S = 0.2
STATUS_PERIOD_S = 0.05
PART_NAMES = ("none", "headlight", "tail", "turn_left", "turn_right", "reverse_light", "buzzer", "steer", "wiper",
              "esc", "lcd")
ESC_MAX_PERCENT = 15


class BenchCar:
    """sense(t) -> dict(pot, light, rear, front, pulses), t being the seconds since the command last changed;
    None is "-" (no echo), "x" is not fitted.
    refusal: None, "ignition", "gear" or "link"; names=True prints part names (the real car prints numbers)."""

    def __init__(self, sense: Callable[[float], Dict], status: Optional[dict] = None, refusal: Optional[str] = None,
                 clock: Callable[[], float] = time.monotonic, names: bool = False, answers: bool = True) -> None:
        self.sense, self.status, self.refusal, self.clock = sense, status or {}, refusal, clock
        self.names, self.answers = names, answers
        self.command = None        # (part, level)
        self.command_at = -1e9
        self.changed_at = 0.0
        self.started_at = clock()
        self.frames = 0
        self._buffer = b""
        self._announced = None
        self._on = False
        self._next_sense = 0.0
        self._next_status = 0.0
        self._seq = 0
        self._out = b""

    def write(self, data):
        self._buffer += data
        while True:
            start = self._buffer.find(b"\xAA\x57")
            if start < 0 or len(self._buffer) - start < TEST_FRAME_SIZE:
                self._buffer = self._buffer[start:] if start >= 0 else self._buffer[-1:]
                return len(data)
            frame, self._buffer = self._buffer[start:start + TEST_FRAME_SIZE], self._buffer[start + TEST_FRAME_SIZE:]
            check = 0
            for byte in frame[2:11]:
                check ^= byte
            if frame[11] == check and frame[2] < len(PART_NAMES) and frame[3] <= 100:
                command = (frame[2], frame[3])
                if command != self.command:
                    self.changed_at = self.clock()
                self.command, self.command_at = command, self.clock()
                self.frames += 1

    def _line(self, text):
        self._out += b"#" + text.encode("ascii") + b"\r\n"

    def _step(self, now):
        active = self.command is not None and now - self.command_at <= LINK_TIMEOUT_S
        if active and self.refusal:
            if self._announced != ("refused", self.command):
                self._line(f"test: refused {self.refusal}")
            self._announced = ("refused", self.command)
            return
        if active and self.answers:
            part, level = self.command
            level = min(level, ESC_MAX_PERCENT) if PART_NAMES[part] == "esc" else level
            if self._announced != ("on", self.command):
                self._line(f"test: on {PART_NAMES[part] if self.names else part} {level}")
                self._announced = ("on", self.command)
            if not self._on:
                self._on, self._next_sense = True, now
            if now >= self._next_sense:
                reading = self.sense(now - self.changed_at)
                text = " ".join(f"{key}={'-' if value is None else value}" for key, value in reading.items())
                self._line(f"sense: {text}")
                self._next_sense = now + SENSE_PERIOD_S
        elif self._on:
            self._on, self._announced = False, None
            self._line("test: off")

    def read(self, count):
        now = self.clock()
        self._step(now)
        if now >= self._next_status:
            self._next_status = now + STATUS_PERIOD_S
            self._seq = (self._seq + 1) % 256
            self._out += status_frame(seq=self._seq, **self.status)
        if not self._out:
            time.sleep(0.002)
        data, self._out = self._out[:count], self._out[count:]
        return data

    def close(self):
        pass
