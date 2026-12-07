"""Serial link to the car.

A dedicated thread sends the latest control frame every `interval_s`, reads the
status frames the car sends back and keeps the newest one. The UI only calls
`send`, `snapshot`, `connect` and `disconnect`; it never touches the port.
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional, Sequence, Tuple

import serial

from .car_state import CarState
from .protocol import ACCEL_FIELD, NEUTRAL_CONTROLS, StatusFrameParser, encode_control

DEFAULT_INTERVAL_S = 0.02
RETRY_INTERVAL_S = 1.0
RESPONSE_TIMEOUT_S = 0.5
WRITE_TIMEOUT_S = 0.1
READ_CHUNK_BYTES = 4096
JOIN_TIMEOUT_S = 2.0

# Controls older than this are replaced by neutral ones (wheel unplugged or UI stalled).
CONTROL_TIMEOUT_S = 0.3

_PORT_ERRORS = (serial.SerialException, OSError)
_log = logging.getLogger(__name__)


def open_serial(device: str, baud: int):
    return serial.serial_for_url(device, baudrate=baud, timeout=0, write_timeout=WRITE_TIMEOUT_S)


@dataclass(frozen=True)
class LinkSnapshot:
    now: float
    running: bool
    connected: bool
    error: str
    device: str
    baud: int
    interval_s: float
    state: Optional[CarState]
    received_at: Optional[float]
    no_response: bool
    tx_bytes: int
    rx_bytes: int
    controls: Tuple[int, ...]
    wheel_lost: bool

    @property
    def live_state(self) -> Optional[CarState]:
        """The newest state, only while the link runs and the car is answering."""
        return self.state if self.running and not self.no_response else None


class Link:
    def __init__(
        self,
        open_port: Callable[[str, int], object] = open_serial,
        clock: Callable[[], float] = time.monotonic,
        on_status: Optional[Callable[[CarState], None]] = None,
        control_timeout_s: float = CONTROL_TIMEOUT_S,
    ) -> None:
        """on_status runs on the link thread for every valid status frame.

        Controls not refreshed by send() within control_timeout_s count as a lost wheel."""
        self._open_port = open_port
        self._clock = clock
        self._on_status = on_status
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._control_timeout_s = control_timeout_s
        self._controls: Optional[Tuple[int, ...]] = None
        self._controls_at = 0.0
        self._accel_held = True
        self._running = False
        self._reset("", 0, DEFAULT_INTERVAL_S)

    def _reset(self, device: str, baud: int, interval_s: float) -> None:
        self._device = device
        self._baud = baud
        self._interval_s = interval_s
        self._port = None
        self._parser = StatusFrameParser()
        self._retry_at = 0.0
        self._started_at = self._clock()
        self._connected = False
        self._error = ""
        self._state: Optional[CarState] = None
        self._received_at: Optional[float] = None
        self._tx_bytes = 0
        self._rx_bytes = 0

    def connect(self, device: str, baud: int, interval_s: float) -> None:
        """Opens the port now (so a wrong port is reported to the caller), then starts the thread.

        Raises serial.SerialException or ValueError when the first open fails; errors after
        that are retried by the thread.
        """
        self.disconnect()
        self._begin(device, baud, interval_s)
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._run, args=(self._stop, interval_s), name="car-link", daemon=True)
        self._thread.start()

    def _begin(self, device: str, baud: int, interval_s: float) -> None:
        port = self._open_port(device, baud)
        with self._lock:
            self._reset(device, baud, interval_s)
            self._port = port
            self._connected = True
            self._running = True

    def disconnect(self) -> None:
        thread, self._thread = self._thread, None
        if thread is not None:
            self._stop.set()
            thread.join(JOIN_TIMEOUT_S)
        with self._lock:
            self._running = False
            self._connected = False

    def send(self, values: Sequence[int]) -> None:
        """Fresh wheel reading: steering, brake, accel, buttons, dpad. Sent on every tick
        until replaced, but only for control_timeout_s; after that neutral controls go out.

        After a time without readings (before the first one, a dropped wheel, stale controls)
        the accel goes out released until the pedal reads released, so a wheel that comes back
        with the pedal down does not move the car; the car holds its own link to the same rule."""
        encode_control(values)
        released = NEUTRAL_CONTROLS[ACCEL_FIELD]
        with self._lock:
            now = self._clock()
            self._accel_held = (self._accel_held or not self._fresh(now)) and values[ACCEL_FIELD] != released
            controls = tuple(values)
            if self._accel_held:
                controls = controls[:ACCEL_FIELD] + (released,) + controls[ACCEL_FIELD + 1:]
            self._controls = controls
            self._controls_at = now

    def drop_controls(self) -> None:
        """The wheel is gone: neutral controls go out until the next send()."""
        with self._lock:
            self._controls = None

    def _fresh(self, now: float) -> bool:
        """Caller holds the lock."""
        return self._controls is not None and now - self._controls_at <= self._control_timeout_s

    def _effective_controls(self, now: float) -> Tuple[Tuple[int, ...], bool]:
        """(controls to send, wheel lost). Caller holds the lock."""
        return (self._controls, False) if self._fresh(now) else (NEUTRAL_CONTROLS, True)

    def snapshot(self) -> LinkSnapshot:
        with self._lock:
            now = self._clock()
            running = self._running
            silent_since = max(self._started_at, self._received_at or 0.0)
            controls, wheel_lost = self._effective_controls(now)
            return LinkSnapshot(
                now=now,
                running=running,
                connected=self._connected,
                error=self._error,
                device=self._device,
                baud=self._baud,
                interval_s=self._interval_s,
                state=self._state,
                received_at=self._received_at,
                no_response=running and now - silent_since > RESPONSE_TIMEOUT_S,
                tx_bytes=self._tx_bytes,
                rx_bytes=self._rx_bytes,
                controls=controls,
                wheel_lost=wheel_lost,
            )

    def _run(self, stop: threading.Event, interval_s: float) -> None:
        deadline = self._clock()
        try:
            while not stop.is_set():
                self._step()
                deadline += interval_s
                now = self._clock()
                if deadline <= now:
                    # Fell behind (a write waited for its timeout): skip, do not catch up in a burst.
                    deadline = now + interval_s
                stop.wait(deadline - now)
        finally:
            self._close_port()

    def _step(self) -> None:
        if self._port is None and not self._reopen():
            return
        if self._send():
            self._receive()

    def _reopen(self) -> bool:
        now = self._clock()
        if now < self._retry_at:
            return False
        try:
            port = self._open_port(self._device, self._baud)
        except (*_PORT_ERRORS, ValueError) as error:
            self._set_error(error)
            return False
        self._port = port
        self._parser = StatusFrameParser()
        with self._lock:
            self._connected = True
            self._error = ""
        return True

    def _send(self) -> bool:
        """False when the port failed and the rest of the tick must be skipped."""
        with self._lock:
            packet = encode_control(self._effective_controls(self._clock())[0])
        try:
            self._port.write(packet)
        except serial.SerialTimeoutException:
            return True
        except _PORT_ERRORS as error:
            self._fail(error)
            return False
        with self._lock:
            self._tx_bytes += len(packet)
        return True

    def _receive(self) -> None:
        try:
            # The port is opened with timeout=0, so read() returns what is already buffered.
            data = self._port.read(READ_CHUNK_BYTES)
        except _PORT_ERRORS as error:
            self._fail(error)
            return
        if not data:
            return
        received_at = self._clock()
        states = self._parser.feed(data)
        with self._lock:
            self._rx_bytes += len(data)
            if states:
                self._state = states[-1]
                self._received_at = received_at
        for state in states:
            self._notify(state)

    def _notify(self, state: CarState) -> None:
        if self._on_status is None:
            return
        try:
            self._on_status(state)
        except Exception:
            # The send loop must outlive a faulty listener: the car stops on silence.
            _log.exception("status listener failed")

    def _fail(self, error: Exception) -> None:
        self._close_port()
        self._set_error(error)

    def _set_error(self, error: Exception) -> None:
        self._retry_at = self._clock() + RETRY_INTERVAL_S
        with self._lock:
            self._connected = False
            self._error = str(error) or type(error).__name__

    def _close_port(self) -> None:
        port, self._port = self._port, None
        if port is None:
            return
        try:
            port.close()
        except _PORT_ERRORS:
            pass
