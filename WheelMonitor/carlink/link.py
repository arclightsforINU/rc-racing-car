"""Serial link to the car.

A dedicated thread sends the latest control frame every `interval_s`, reads the
status frames the car sends back and keeps the newest one. The UI only calls
`send`, `snapshot`, `connect` and `disconnect`; it never touches the port.
"""
from __future__ import annotations

import errno
import logging
import re
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Optional, Sequence, Tuple

import serial

from .car_state import CarState, Status
from .protocol import (ACCEL_FIELD, BANNER_LINE, BENCH_LINE, BUTTONS_FIELD, DPAD_FIELD, NEUTRAL_CONTROLS, SERIAL_BAUD, Cue,
                       StatusFrameParser, TestPart, encode_control, encode_cue, encode_test)

DEFAULT_INTERVAL_S = 0.02
RETRY_INTERVAL_S = 1.0
RESPONSE_TIMEOUT_S = 0.5
WRITE_TIMEOUT_S = 0.1
READ_CHUNK_BYTES = 4096
JOIN_TIMEOUT_S = 2.0
# Each cue frame rides after this many consecutive control frames, so one lost frame over
# Bluetooth does not lose the cue; the car plays a sequence number once.
CUE_REPEATS = 3
CONSOLE_LINES = 40   # the car's console lines kept per connection (boot banner, faults)
# The circuit check's lines (carlink.circuit) are kept apart: its readings arrive five times a second and
# would push the boot banner and the faults out of the console. Unread ones beyond this are dropped.
BENCH_LINES = 200

# Controls older than this are replaced by neutral ones (wheel unplugged or UI stalled).
CONTROL_TIMEOUT_S = 0.3

RATE_WINDOW_S = 1.0
SEQ_MODULO = 256

# A restarted car numbers its status frames from 0 again and prints its banner. Neither alone proves
# a restart: the car also reprints the banner when its link comes back after a drop, and a lost
# stretch of frames can look like a jump in the numbers. Both within RESTART_PAIR_S do.
BOOT_SEQ_FRAMES = 8
MAX_PLAUSIBLE_GAP = 10   # frames that fit in RESPONSE_TIMEOUT_S at the car's 20 Hz
RESTART_PAIR_S = 1.0

# The inputs held back after a gap, besides the button bits: the accelerator and the d-pad, each one
# bit of a "pressed" mask above the 16 button bits.
_HELD_FIELDS = ((ACCEL_FIELD, 1 << 16), (DPAD_FIELD, 1 << 17))

_PORT_ERRORS = (serial.SerialException, OSError)
_log = logging.getLogger(__name__)

# Why opening a port failed. The errno is on the exception (pyserial on POSIX) or only in its text
# (pyserial on Windows: "PermissionError(13, ...)").
_OPEN_CAUSES = {errno.ENOENT: "gone", errno.ENXIO: "gone", errno.ENODEV: "gone",
                errno.EBUSY: "busy", errno.EACCES: "busy", errno.EAGAIN: "busy"}   # EAGAIN: flock held
_ERRNO_IN_TEXT = re.compile(r"(?:Errno |Error\()(\d+)")


def open_failure_cause(error: Exception) -> str:
    """"gone" (no such port), "busy" (another program holds it) or "other"."""
    number = getattr(error, "errno", None)
    if number is None:
        found = _ERRNO_IN_TEXT.search(str(error))
        number = int(found.group(1)) if found else None
    return _OPEN_CAUSES.get(number, "other")


def open_serial(device: str):
    # exclusive: a second program gets "busy" instead of silently sharing the bytes. pyserial locks
    # with flock on POSIX and ignores it on Windows, where a COM port is exclusive anyway.
    return serial.serial_for_url(device, baudrate=SERIAL_BAUD, timeout=0, write_timeout=WRITE_TIMEOUT_S,
                                 exclusive=True)


@dataclass(frozen=True)
class LinkSnapshot:
    now: float
    running: bool
    connected: bool
    error: str
    device: str
    interval_s: float
    state: Optional[CarState]
    received_at: Optional[float]
    no_response: bool
    tx_bytes: int
    rx_bytes: int
    controls: Tuple[int, ...]
    wheel_lost: bool
    tx_frames: int
    rx_frames: int
    tx_hz: float
    rx_hz: float
    # Status frames the car numbered but that never arrived, counted only between frames
    # less than RESPONSE_TIMEOUT_S apart (a longer silence may have wrapped the counter).
    seq_gaps: int
    rejected_frames: int
    console: Tuple[Tuple[float, str], ...]   # (received_at, text) of the car's console lines, oldest first
    error_cause: str                  # why the port failed: "gone", "busy", "other"; "" without an error
    stray_bytes: int                  # bytes received since the last valid status frame
    signal_lost_s: float              # how long the car has reported SIGNAL_LOST in a row, 0 when it does not
    first_frame_at: Optional[float]   # when the first status frame of this connection arrived
    car_restarts: int                 # restarts of the car seen in this connection
    car_restarted_at: Optional[float]
    sketch_version: str               # from the car's banner line, "" until it has been heard

    @property
    def live_state(self) -> Optional[CarState]:
        """The newest state, only while the link runs and the car is answering."""
        return self.state if self.running and not self.no_response else None


def _pressed(values: Sequence[int]) -> int:
    return values[BUTTONS_FIELD] | sum(bit for field, bit in _HELD_FIELDS if values[field] != NEUTRAL_CONTROLS[field])


def _without(values: Sequence[int], held: int) -> Tuple[int, ...]:
    controls = list(values)
    controls[BUTTONS_FIELD] &= ~held
    for field, bit in _HELD_FIELDS:
        if held & bit:
            controls[field] = NEUTRAL_CONTROLS[field]
    return tuple(controls)


def _rate(times: deque, now: float) -> float:
    """Events per second over the last RATE_WINDOW_S; drops older entries. Caller holds the lock."""
    while times and now - times[0] > RATE_WINDOW_S:
        times.popleft()
    return len(times) / RATE_WINDOW_S


class Link:
    def __init__(
        self,
        open_port: Callable[[str], object] = open_serial,
        clock: Callable[[], float] = time.monotonic,
        on_status: Optional[Callable[[CarState, Tuple[int, ...]], None]] = None,
        control_timeout_s: float = CONTROL_TIMEOUT_S,
    ) -> None:
        """on_status runs on the link thread for every valid status frame, with the controls
        sent in the same step.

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
        self._held = 0
        self._running = False
        # Not reset per connection: the car forgets the last sequence number after a link drop,
        # so counting on across reconnects is always safe.
        self._cue_seq = 0
        self._cue_frame = b""
        self._cue_left = 0
        self._test_frame = b""
        self._reset("", DEFAULT_INTERVAL_S)

    def _reset(self, device: str, interval_s: float) -> None:
        self._device = device
        self._interval_s = interval_s
        self._port = None
        self._parser = StatusFrameParser()
        self._retry_at = 0.0
        self._started_at = self._clock()
        self._connected = False
        self._error = ""
        self._error_cause = ""
        self._state: Optional[CarState] = None
        self._received_at: Optional[float] = None
        self._tx_bytes = 0
        self._rx_bytes = 0
        self._sent: Tuple[int, ...] = NEUTRAL_CONTROLS
        self._tx_times: deque = deque()
        self._rx_times: deque = deque()
        self._tx_frames = 0
        self._rx_frames = 0
        self._seq_gaps = 0
        self._console: deque = deque(maxlen=CONSOLE_LINES)
        self._bench: deque = deque(maxlen=BENCH_LINES)
        self._stray_bytes = 0
        self._signal_lost_since: Optional[float] = None
        self._first_frame_at: Optional[float] = None
        self._boot_marks: dict = {}
        self._car_restarts = 0
        self._car_restarted_at: Optional[float] = None
        self._sketch_version = ""

    def connect(self, device: str, interval_s: float) -> None:
        """Opens the port now (so a wrong port is reported to the caller), then starts the thread.

        Raises serial.SerialException or ValueError when the first open fails; the failure stays in
        the snapshot (error, error_cause) until the next connect. Errors after that are retried by
        the thread.
        """
        self.disconnect()
        try:
            self._begin(device, interval_s)
        except (*_PORT_ERRORS, ValueError) as error:
            with self._lock:
                self._reset(device, interval_s)
            self._record_error(error, opening=True)
            raise
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._run, args=(self._stop, interval_s), name="car-link", daemon=True)
        self._thread.start()

    def _begin(self, device: str, interval_s: float) -> None:
        port = self._open_port(device)
        with self._lock:
            self._reset(device, interval_s)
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
            self._cue_left = 0
            self._test_frame = b""

    def send(self, values: Sequence[int]) -> None:
        """Fresh wheel reading: steering, brake, accel, buttons, dpad. Sent on every tick
        until replaced, but only for control_timeout_s; after that neutral controls go out.

        After a time without readings (before the first one, a dropped wheel, stale controls, a
        sign-in) every input that was pressed when the reading came back goes out released until
        it reads released: the accelerator, each button bit, the d-pad until it is centred. A
        wheel that comes back with the pedal down or a paddle held does not move or shift the
        car; the car holds its own link to the same rule for the accelerator. Steering and
        brake always go through."""
        encode_control(values)
        pressed = _pressed(values)
        with self._lock:
            now = self._clock()
            self._held = pressed if not self._fresh(now) else self._held & pressed
            self._controls = _without(values, self._held)
            self._controls_at = now

    def send_cue(self, cue: Cue, name: str = "") -> None:
        """Asks the car to play a cue (buzzer melody and LCD greeting); replaces a cue not yet
        sent in full. Raises ValueError for a name encode_cue refuses."""
        frame = encode_cue(cue, self._cue_seq + 1, name)
        with self._lock:
            self._cue_seq = (self._cue_seq + 1) & 0x0F
            self._cue_frame = frame
            self._cue_left = CUE_REPEATS

    def set_test(self, part: TestPart, level: int) -> None:
        """Commands one part of the circuit check on every tick until replaced or cleared. The car
        follows the frames only while they keep coming. Raises ValueError for a level encode_test refuses."""
        frame = encode_test(part, level)
        with self._lock:
            self._test_frame = frame

    def clear_test(self) -> None:
        with self._lock:
            self._test_frame = b""

    def take_bench(self) -> Tuple[Tuple[float, str], ...]:
        """The circuit check's console lines received since the last call, as (received_at, text)."""
        with self._lock:
            lines = tuple(self._bench)
            self._bench.clear()
        return lines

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
                interval_s=self._interval_s,
                state=self._state,
                received_at=self._received_at,
                no_response=running and now - silent_since > RESPONSE_TIMEOUT_S,
                tx_bytes=self._tx_bytes,
                rx_bytes=self._rx_bytes,
                controls=controls,
                wheel_lost=wheel_lost,
                tx_frames=self._tx_frames,
                rx_frames=self._rx_frames,
                tx_hz=_rate(self._tx_times, now),
                rx_hz=_rate(self._rx_times, now),
                seq_gaps=self._seq_gaps,
                rejected_frames=self._parser.rejected,
                console=tuple(self._console),
                error_cause=self._error_cause,
                stray_bytes=self._stray_bytes,
                signal_lost_s=0.0 if self._signal_lost_since is None else now - self._signal_lost_since,
                first_frame_at=self._first_frame_at,
                car_restarts=self._car_restarts,
                car_restarted_at=self._car_restarted_at,
                sketch_version=self._sketch_version,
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
            port = self._open_port(self._device)
        except (*_PORT_ERRORS, ValueError) as error:
            self._record_error(error, opening=True)
            return False
        self._port = port
        self._parser = StatusFrameParser()
        with self._lock:
            self._connected = True
            self._error = ""
            self._error_cause = ""
        _log.info("port %s open again", self._device)
        return True

    def _send(self) -> bool:
        """False when the port failed and the rest of the tick must be skipped."""
        with self._lock:
            controls = self._effective_controls(self._clock())[0]
            cue = self._cue_frame if self._cue_left else b""
            packet = encode_control(controls) + cue + self._test_frame
        try:
            self._port.write(packet)
        except serial.SerialTimeoutException:
            return True
        except _PORT_ERRORS as error:
            self._fail(error)
            return False
        with self._lock:
            self._tx_bytes += len(packet)
            if cue and cue == self._cue_frame:
                self._cue_left -= 1
            self._sent = controls
            self._tx_frames += 1
            self._tx_times.append(self._clock())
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
        lines = self._parser.take_lines()
        bench = [line for line in lines if BENCH_LINE.fullmatch(line)]
        lines = [line for line in lines if not BENCH_LINE.fullmatch(line)]
        for line in lines:
            _log.info("car: %s", line)
        with self._lock:
            self._rx_bytes += len(data)
            self._stray_bytes = 0 if states else self._stray_bytes + len(data)
            self._console.extend((received_at, line) for line in lines)
            self._bench.extend((received_at, line) for line in bench)
            for state in states:
                self._count_frame(state, received_at)
            for banner in filter(None, map(BANNER_LINE.fullmatch, lines)):
                self._sketch_version = banner.group(1)
                self._note_boot("banner", received_at)
        for state in states:
            self._notify(state)

    def _count_frame(self, state: CarState, received_at: float) -> None:
        """Caller holds the lock."""
        previous, at = self._state, self._received_at
        skipped = None if previous is None else (state.seq - previous.seq - 1) % SEQ_MODULO
        if skipped is not None and state.seq <= BOOT_SEQ_FRAMES < previous.seq and skipped > MAX_PLAUSIBLE_GAP:
            self._note_boot("frames", received_at)
        elif skipped is not None and at is not None and received_at - at <= RESPONSE_TIMEOUT_S:
            self._seq_gaps += skipped
        if Status.SIGNAL_LOST not in state.status:
            self._signal_lost_since = None
        elif self._signal_lost_since is None:
            self._signal_lost_since = received_at
        if self._first_frame_at is None:
            self._first_frame_at = received_at
        self._state = state
        self._received_at = received_at
        self._rx_frames += 1
        self._rx_times.append(received_at)

    def _note_boot(self, evidence: str, at: float) -> None:
        """Caller holds the lock."""
        marks = {kind: seen for kind, seen in {**self._boot_marks, evidence: at}.items() if at - seen <= RESTART_PAIR_S}
        self._boot_marks = marks
        if len(marks) < 2:
            return
        self._boot_marks = {}
        self._car_restarts += 1
        self._car_restarted_at = at
        _log.warning("car restarted (%d in this connection): status numbers began again and the banner was printed",
                     self._car_restarts)

    def _notify(self, state: CarState) -> None:
        if self._on_status is None:
            return
        try:
            self._on_status(state, self._sent)
        except Exception:
            # The send loop must outlive a faulty listener: the car stops on silence.
            _log.exception("status listener failed")

    def _fail(self, error: Exception) -> None:
        self._close_port()
        self._record_error(error, opening=False)

    def _record_error(self, error: Exception, opening: bool) -> None:
        """A port that worked and then failed is gone, whatever the OS calls the error: on Windows a
        pulled USB cable reads "Access is denied", which is "busy" only when opening."""
        text = str(error) or type(error).__name__
        cause = open_failure_cause(error) if opening else "gone"
        self._retry_at = self._clock() + RETRY_INTERVAL_S
        with self._lock:
            news = text != self._error
            self._connected = False
            self._error, self._error_cause = text, cause
        if news:
            _log.warning("port %s: %s (%s)", self._device, text, cause)

    def _close_port(self) -> None:
        port, self._port = self._port, None
        if port is None:
            return
        try:
            port.close()
        except _PORT_ERRORS:
            pass
