"""Circuit check: the laptop commands one stage 1 part at a time (the test frame, protocol.encode_test)
and a person says whether it works, like a scan tool's actuation test; sensors are judged from the
car's readings. Nothing here imports Qt.

The car answers with console lines (carlink.protocol.BENCH_LINE): "test: on <part number> <level>",
"test: refused ignition|gear|link", "test: off" and, every 200 ms while the check runs,
"sense: pot=<0-1023> light=<0-1023> rear=<cm|-> front=<cm|-|x> pulses=<n|x>" ("-" no echo, "x" not fitted).

STEPS is the whole procedure as data: each step names the part it commands, the question or sensor
rule of each stage, and the design page circuit (carlink/circuit_data) that says what to check
when it fails. The CircuitCheck state machine walks that table and has no per-part code.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, replace
from enum import Enum
from typing import Callable, Dict, Iterable, List, Optional, Protocol, Set, Tuple, Union

from .car_state import CarState, Gear, Limit, Status
from .protocol import TestPart

_log = logging.getLogger(__name__)

# ---------- thresholds (the sensor rules; boundaries are inclusive) ----------

POT_LOW_MAX = 50           # the knob must read this or less at one end ...
POT_HIGH_MIN = 970         # ... and this or more at the other
LIGHT_DROP_PERCENT = 30    # covered by a hand, the reading falls by at least this share of its baseline
LIGHT_BASELINE_S = 1.5     # the baseline is the mean of the readings in this time after the first one
LIGHT_STUCK_LOW = 5        # a reading that never leaves 0..this: CdS open (or A2 floating)
LIGHT_STUCK_HIGH = 1018    # a reading that never leaves this..1023: the 10 kohm to GND is open
SONAR_MIN_CM = 5           # a hand 10-20 cm away must read inside this band
SONAR_MAX_CM = 30
ADC_MAX = 1023             # full scale of the pot and light readings
SONAR_SCALE_CM = 100       # the sonar bar's full scale on screen
ESC_TEST_PERCENT = 15      # the car clamps to the same value (TEST_ESC_MAX_PCT in rc_car/settings.h)
ESC_RUN_S = 2.0            # counted from the moment the ESC has finished arming
WIPER_RAMP_S = 1.0         # the wiper level goes straight to the servo, so it is raised in steps
WIPER_RAMP_STEPS = 10

# ---------- timing ----------

ACK_TIMEOUT_S = 1.5        # the car must say "test: on" this soon after a command
SENSE_TIMEOUT_S = 1.5      # ... and send a reading this soon after the ack
PASS_HOLD_S = 1.0          # a passed sensor stays on screen this long
POT_WINDOW_S = 25.0
LIGHT_WINDOW_S = 25.0
SONAR_WINDOW_S = 20.0

YES, NO, REVERSED = "yes", "no", "reversed"
YES_NO = (YES, NO)
YES_NO_REVERSED = (YES, NO, REVERSED)


# ---------- the car's console lines ----------

@dataclass(frozen=True)
class TestOn:
    __test__ = False
    part: TestPart
    level: int


@dataclass(frozen=True)
class TestRefused:
    __test__ = False
    reason: str   # ignition, gear or link


@dataclass(frozen=True)
class TestOff:
    __test__ = False


@dataclass(frozen=True)
class Sense:
    pot: int
    light: int
    rear_cm: Optional[int]    # None: no echo
    front_cm: Optional[int]   # None: no echo, or not fitted
    pulses: Optional[int]     # None: no wheel speed sensor


BenchEvent = Union[TestOn, TestRefused, TestOff, Sense]


def _number(token: str) -> Optional[int]:
    return int(token) if token.isdigit() else None


def _test_on(match: "re.Match[str]") -> Optional[TestOn]:
    try:
        return TestOn(TestPart(int(match[1])), int(match[2]))
    except ValueError:
        return None


def _sense(match: "re.Match[str]") -> Sense:
    pot, light, rear, front, pulses = match.groups()
    return Sense(int(pot), int(light), _number(rear), _number(front), _number(pulses))


CAR_REFUSALS = ("ignition", "gear", "link")   # what the car says in "test: refused <reason>"

_BENCH_LINES: Tuple[Tuple["re.Pattern[str]", Callable[["re.Match[str]"], Optional[BenchEvent]]], ...] = (
    (re.compile(r"test: on (\d+) (\d+)"), _test_on),
    (re.compile(rf"test: refused ({'|'.join(CAR_REFUSALS)})"), lambda m: TestRefused(m[1])),
    (re.compile(r"test: off"), lambda m: TestOff()),
    (re.compile(r"sense: pot=(\d+) light=(\d+) rear=(\d+|-) front=(\d+|-|x) pulses=(\d+|x)"), _sense),
)


def parse_bench_line(text: str) -> Optional[BenchEvent]:
    """None for a line that is not one of the check's lines or does not parse."""
    for pattern, build in _BENCH_LINES:
        match = pattern.fullmatch(text)
        if match:
            return build(match)
    return None


# ---------- sensor rules ----------

@dataclass(frozen=True)
class Verdict:
    ok: bool
    reason: str = ""   # a strings key suffix under circuit.fix. when not ok
    detail: str = ""   # what was measured, for the log and the report


class SensorRule(Protocol):
    window_s: float
    reasons: Tuple[str, ...]   # every Verdict.reason it can give

    def update(self, sense: Sense, t: float) -> None: ...

    def verdict(self, expired: bool) -> Optional[Verdict]:
        """None while undecided and not expired; a verdict once decided or expired."""

    def progress(self) -> Dict[str, object]:
        """What the screen shows: value (the live reading or None), max (the bar's full scale), marks (positions
        on the bar), prompt (a strings key) with args for its %1 %2, and goals [{key, args, reached}]."""




class PotSweep:
    """Turned end to end: it must read POT_LOW_MAX or less and POT_HIGH_MIN or more."""
    window_s = POT_WINDOW_S
    reasons = ("pot.unmoved", "pot.low_end", "pot.high_end")

    def __init__(self) -> None:
        self.value: Optional[int] = None
        self.low: Optional[int] = None
        self.high: Optional[int] = None

    def update(self, sense: Sense, t: float) -> None:
        self.value = sense.pot
        self.low = sense.pot if self.low is None else min(self.low, sense.pot)
        self.high = sense.pot if self.high is None else max(self.high, sense.pot)

    def _reached(self) -> Tuple[bool, bool]:
        return (self.low is not None and self.low <= POT_LOW_MAX,
                self.high is not None and self.high >= POT_HIGH_MIN)

    def verdict(self, expired: bool) -> Optional[Verdict]:
        low, high = self._reached()
        detail = f"min {self.low} max {self.high}"
        if low and high:
            return Verdict(True, detail=detail)
        if not expired:
            return None
        reason = {(False, False): "unmoved", (False, True): "low_end", (True, False): "high_end"}[(low, high)]
        return Verdict(False, f"pot.{reason}", detail)

    def progress(self) -> Dict[str, object]:
        low, high = self._reached()
        return {"value": self.value, "max": ADC_MAX, "marks": [POT_LOW_MAX, POT_HIGH_MIN],
                "prompt": "circuit.sense.pot", "args": [],
                "goals": [{"key": "circuit.sense.pot.low", "args": [POT_LOW_MAX], "reached": low},
                          {"key": "circuit.sense.pot.high", "args": [POT_HIGH_MIN], "reached": high}]}


class LightDrop:
    """Uncovered first (the baseline), then covered by a hand: the reading must fall by LIGHT_DROP_PERCENT.
    A baseline at the bottom of the scale cannot show a drop, so it never passes."""
    window_s = LIGHT_WINDOW_S
    reasons = ("light.stuck_low", "light.stuck_high", "light.no_drop")

    def __init__(self) -> None:
        self.first_at: Optional[float] = None
        self.samples: List[int] = []
        self.value: Optional[int] = None
        self.low: Optional[int] = None
        self.high: Optional[int] = None
        self.measuring = True
        self.covered = False

    @property
    def baseline(self) -> Optional[float]:
        return sum(self.samples) / len(self.samples) if self.samples else None

    def _drop_reaches(self, value: int) -> bool:
        baseline = self.baseline
        return baseline is not None and baseline > LIGHT_STUCK_LOW and value * 100 <= baseline * (100 - LIGHT_DROP_PERCENT)

    def update(self, sense: Sense, t: float) -> None:
        self.first_at = t if self.first_at is None else self.first_at
        self.value = sense.light
        self.low = sense.light if self.low is None else min(self.low, sense.light)
        self.high = sense.light if self.high is None else max(self.high, sense.light)
        self.measuring = t - self.first_at <= LIGHT_BASELINE_S
        if self.measuring:
            self.samples.append(sense.light)
            return
        self.covered = self.covered or self._drop_reaches(sense.light)

    def verdict(self, expired: bool) -> Optional[Verdict]:
        baseline = self.baseline
        detail = f"baseline {None if baseline is None else round(baseline)} min {self.low} max {self.high}"
        if self.covered:
            return Verdict(True, detail=detail)
        if not expired:
            return None
        if self.high is not None and self.high <= LIGHT_STUCK_LOW:
            return Verdict(False, "light.stuck_low", detail)
        if self.low is not None and self.low >= LIGHT_STUCK_HIGH:
            return Verdict(False, "light.stuck_high", detail)
        return Verdict(False, "light.no_drop", detail)

    def progress(self) -> Dict[str, object]:
        baseline = self.baseline
        threshold = None if baseline is None or self.measuring else baseline * (100 - LIGHT_DROP_PERCENT) / 100
        marks = [] if threshold is None else [round(baseline), round(threshold)]
        prompt = "circuit.sense.light.baseline" if self.measuring else "circuit.sense.light.cover"
        return {"value": self.value, "max": ADC_MAX, "marks": marks, "prompt": prompt, "args": [LIGHT_DROP_PERCENT],
                "goals": [], "measuring": self.measuring}


class DistanceBand:
    """A hand 10-20 cm from the sonar must read inside SONAR_MIN_CM..SONAR_MAX_CM."""
    window_s = SONAR_WINDOW_S

    def __init__(self, key: str, field: str) -> None:
        self.key = key
        self.field = field
        self.reasons = (f"{key}.no_echo", f"{key}.out_of_band")
        self.value: Optional[int] = None
        self.echoed = False
        self.hit = False

    def update(self, sense: Sense, t: float) -> None:
        self.value = getattr(sense, self.field)
        self.echoed = self.echoed or self.value is not None
        self.hit = self.hit or (self.value is not None and SONAR_MIN_CM <= self.value <= SONAR_MAX_CM)

    def verdict(self, expired: bool) -> Optional[Verdict]:
        detail = "last -" if self.value is None else f"last {self.value} cm"
        if self.hit:
            return Verdict(True, detail=detail)
        if not expired:
            return None
        return Verdict(False, f"{self.key}.{'out_of_band' if self.echoed else 'no_echo'}", detail)

    def progress(self) -> Dict[str, object]:
        return {"value": self.value, "max": SONAR_SCALE_CM, "marks": [SONAR_MIN_CM, SONAR_MAX_CM],
                "prompt": f"circuit.sense.{self.key}", "args": [SONAR_MIN_CM, SONAR_MAX_CM], "goals": []}


# ---------- the procedure ----------

@dataclass(frozen=True)
class Watch:
    """A reading that must rise while an output stage runs; it decides another step's result."""
    field: str
    step: str
    reason: str


@dataclass(frozen=True)
class Stage:
    """One command and one judgement. key names its texts (circuit.q.<key>, circuit.fix.<key>.<answer>).
    A stage with a rule is judged from the readings; any other asks the person."""
    key: str
    level: int = 0
    answers: Tuple[str, ...] = YES_NO
    hold_s: Optional[float] = None    # the car runs this long, then stops (the person answers afterwards)
    ramp_s: Optional[float] = None    # the level rises from 0 to `level` in RAMP_STEPS steps over this long
    rule: Optional[Callable[[], SensorRule]] = None
    watch: Optional[Watch] = None


@dataclass(frozen=True)
class Step:
    id: str
    part: TestPart
    circuit: str                      # id in carlink/circuit_data ("" = the design page has none)
    stages: Tuple[Stage, ...]         # empty: judged during another step (judged_by)
    also: Tuple[str, ...] = ()        # shared circuits worth a look when this one fails (5V, GND, servo power)
    needs: str = ""                   # a CarState flag that must be set for the step to be in the run
    confirm: bool = False             # the person must say the wheels are off the ground first
    judged_by: str = ""

    @property
    def rerun_id(self) -> str:
        return self.judged_by or self.id


STEPS: Tuple[Step, ...] = (
    Step("lcd", TestPart.LCD, "lcd", (Stage("lcd", 100),), also=("v5", "gnd")),
    Step("headlight", TestPart.HEADLIGHT, "head", (Stage("headlight", 100),), also=("gnd",)),
    Step("tail", TestPart.TAIL, "tail", (Stage("tail.dim", 20), Stage("tail.bright", 100)), also=("gnd",)),
    Step("turn_left", TestPart.TURN_LEFT, "turn", (Stage("turn_left", 100),), also=("gnd",)),
    Step("turn_right", TestPart.TURN_RIGHT, "turn", (Stage("turn_right", 100),), also=("gnd",)),
    Step("reverse_light", TestPart.REVERSE_LIGHT, "rev", (Stage("reverse_light", 100),), also=("gnd",)),
    Step("buzzer", TestPart.BUZZER, "buzz", (Stage("buzzer", 100),), also=("gnd",)),
    Step("steer", TestPart.STEER, "steer",
         (Stage("steer.left", 0, YES_NO_REVERSED), Stage("steer.centre", 50), Stage("steer.right", 100, YES_NO_REVERSED)),
         also=("esc", "gnd")),
    Step("wiper", TestPart.WIPER, "wiper", (Stage("wiper", 100, ramp_s=WIPER_RAMP_S),), also=("esc", "gnd")),
    Step("pot", TestPart.NONE, "pot", (Stage("pot", rule=PotSweep),), also=("v5", "gnd")),
    Step("light", TestPart.NONE, "cds", (Stage("light", rule=LightDrop),), also=("v5", "gnd")),
    Step("rear_sonar", TestPart.NONE, "sonar", (Stage("rear", rule=lambda: DistanceBand("rear", "rear_cm")),),
         also=("v5", "gnd")),
    Step("front_sonar", TestPart.NONE, "", (Stage("front", rule=lambda: DistanceBand("front", "front_cm")),),
         needs="has_front_sonar"),
    Step("esc", TestPart.ESC, "esc",
         (Stage("esc.forward", ESC_TEST_PERCENT, YES_NO_REVERSED, hold_s=ESC_RUN_S,
                watch=Watch("pulses", "wheel_speed", "wheel_speed.no_pulses")),),
         also=("gnd",), confirm=True),
    Step("wheel_speed", TestPart.NONE, "", (), needs="has_wheel_speed", judged_by="esc"),
)
STEP_BY_ID = {step.id: step for step in STEPS}
assert len(STEP_BY_ID) == len(STEPS)


# ---------- the session ----------

class Outcome(str, Enum):
    PASS = "pass"
    FAIL = "fail"                # the part was judged and does not work
    REFUSED = "refused"          # the car did not run the test (refused, silent, no acknowledgement): not judged
    SKIPPED = "skipped"
    UNANSWERED = "unanswered"    # never reached, or no answer came


@dataclass(frozen=True)
class Result:
    step: str
    outcome: Outcome
    reason: str = ""    # strings key suffix under circuit.fix.; empty for pass, skipped and unanswered
    detail: str = ""    # what was measured


class Phase(str, Enum):
    IDLE = "idle"
    CONFIRM = "confirm"    # waiting for "the wheels are off the ground"
    WAIT = "wait"          # command sent, waiting for the car's "test: on"
    RUN = "run"            # a timed run (ESC)
    ASK = "ask"            # the car acknowledged; the person answers
    SENSE = "sense"        # the readings are judged
    FAILED = "failed"      # the stage ended without a pass; retry or go on
    RESULTS = "results"


IN_FLIGHT = frozenset({Phase.WAIT, Phase.RUN, Phase.ASK, Phase.SENSE})
ACTIVE = IN_FLIGHT | {Phase.CONFIRM, Phase.FAILED}


@dataclass(frozen=True)
class Environment:
    """What the entry rules look at."""
    live: bool                      # False while a run log is replayed
    state: Optional[CarState]       # None unless the car answers
    signed_in: bool                 # a profile is signed in (not a guest)


# The first rule that holds is the reason the check cannot run.
BLOCKERS: Tuple[Tuple[str, Callable[[Environment], bool]], ...] = (
    ("replay", lambda e: not e.live),
    ("silent", lambda e: e.state is None),
    ("session", lambda e: not e.signed_in),
    ("ignition", lambda e: Status.IGNITION in e.state.status),
    ("gear", lambda e: e.state.gear != Gear.P),
)


def blocker(env: Environment) -> str:
    """Why the check cannot run now, or "". Rules after "silent" need the car's state."""
    return next((why for why, holds in BLOCKERS if holds(env)), "")


def text_keys() -> Set[str]:
    """Every strings key the screens read for STEPS (tests check that each has text)."""
    keys = {f"circuit.blocker.{why}" for why, _ in BLOCKERS} | {f"circuit.step.{step.id}" for step in STEPS}
    refusals = (*CAR_REFUSALS, *(why for why, _ in BLOCKERS), "ended")
    reasons = {"no_ack", "no_sense", *(f"refused.{why}" for why in refusals)}
    for stage in (stage for step in STEPS for stage in step.stages):
        if stage.rule is None:
            keys.add(f"circuit.q.{stage.key}")
            reasons |= {f"{stage.key}.{answer}" for answer in stage.answers if answer != YES}
        else:
            reasons |= set(stage.rule().reasons)
        if stage.watch is not None:
            reasons.add(stage.watch.reason)
    return keys | {f"circuit.fix.{reason}" for reason in reasons}


class TestLink(Protocol):
    __test__ = False

    def set_test(self, part: TestPart, level: int) -> None: ...

    def clear_test(self) -> None: ...


class CircuitCheck:
    """Walks STEPS. The owner calls tick() with every console line the check's events came in and
    keeps its wheel controls neutral while `active`; user actions are the methods below."""

    def __init__(self, link: TestLink) -> None:
        self._link = link
        self._now = 0.0
        self._phase = Phase.IDLE
        self._rows: Tuple[Step, ...] = ()
        self._results: Dict[str, Result] = {}
        self._queue: List[Step] = []
        self._plan: Tuple[str, ...] = ()
        self._confirmed: set = set()
        self._finished: Optional[Tuple[Result, ...]] = None
        self._events = {TestOn: self._on_test_on, TestRefused: self._on_refused, TestOff: self._on_off,
                        Sense: self._on_sense}
        self._timeouts = {Phase.WAIT: self._wait_timeout, Phase.RUN: self._run_timeout,
                          Phase.ASK: self._ramp, Phase.SENSE: self._sense_timeout}
        self._reset_stage()

    # ----- reading it -----

    @property
    def active(self) -> bool:
        return self._phase in ACTIVE

    @property
    def phase(self) -> Phase:
        return self._phase

    @property
    def results(self) -> Tuple[Result, ...]:
        return tuple(self._results[step.id] for step in self._rows)

    def result(self, step_id: str) -> Result:
        return self._results[step_id]

    def take_finished(self) -> Optional[Tuple[Result, ...]]:
        """The results of a run that has just ended, once."""
        finished, self._finished = self._finished, None
        return finished

    # ----- user actions -----

    def start(self, env: Environment, only: str = "") -> None:
        """Runs every step the car has parts for, or, with `only`, the step with that rerun_id again.
        Raises PermissionError(reason) when blocker(env) is not empty, ValueError for an unknown step."""
        if self.active:
            raise RuntimeError("the check is running")
        why = blocker(env)
        if why:
            raise PermissionError(why)
        if only:
            targets = [s for s in self._rows if s.rerun_id == only]
            if not targets:
                raise ValueError(f"no step to run again: {only!r}")
        else:
            self._rows = tuple(s for s in STEPS if not s.needs or getattr(env.state, s.needs))
            targets = list(self._rows)
        self._results.update({s.id: Result(s.id, Outcome.UNANSWERED) for s in targets})
        self._queue = [s for s in targets if s.stages]
        self._plan = tuple(s.id for s in self._queue)
        self._confirmed.clear()
        self._finished = None
        self._reset_stage()
        self._next_step()

    def confirm(self) -> None:
        self._require(Phase.CONFIRM)
        self._confirmed.add(self._step.id)
        self._begin_stage()

    def answer(self, answer: str) -> None:
        self._require(Phase.ASK)
        if answer not in self._stage.answers:
            raise ValueError(f"{self._stage.key} takes {self._stage.answers}, not {answer!r}")
        if answer != YES:
            self._end(Outcome.FAIL, f"{self._stage.key}.{answer}")
            return
        self._stage_passed()

    def repeat(self) -> None:
        """Commands the stage again (a lamp that was missed, another ESC run)."""
        self._require(Phase.ASK)
        self._begin_stage()

    def judge(self) -> None:
        """The person says nothing changes: judge what was read so far."""
        self._require(Phase.SENSE)
        if not self._passed:
            self._judge(self._rule.verdict(True))

    def skip(self) -> None:
        if self._phase not in IN_FLIGHT | {Phase.CONFIRM}:
            raise RuntimeError(f"nothing to skip in {self._phase.value}")
        self._record(Result(self._step.id, Outcome.SKIPPED))
        self._next_step()

    def retry(self) -> None:
        self._require(Phase.FAILED)
        self._queue.insert(0, self._step)
        self._next_step()

    def next(self) -> None:
        self._require(Phase.FAILED)
        self._next_step()

    def abort(self) -> None:
        """Ends the check wherever it is; steps not answered stay unanswered."""
        if self._phase in ACTIVE:
            self._link.clear_test()
            self._phase = Phase.IDLE
            self._queue.clear()
            self._reset_stage()

    def review(self) -> None:
        """Shows the results of the last run again."""
        if self._phase is Phase.IDLE and self._rows:
            self._phase = Phase.RESULTS

    def close(self) -> None:
        """Leaves the results page."""
        if self._phase is Phase.RESULTS:
            self._phase = Phase.IDLE

    # ----- the tick -----

    def tick(self, now: float, env: Environment, lines: Iterable[Tuple[float, str]]) -> None:
        self._now = now
        self._arming = env.state is not None and env.state.limit is Limit.ARMING
        for _, text in lines:
            event = parse_bench_line(text)
            if event is not None:
                self._events[type(event)](event)
        if self._phase not in ACTIVE:
            return
        why = blocker(env)
        if why and self._phase in IN_FLIGHT:
            self._end(Outcome.REFUSED, f"refused.{why}")
            return
        handler = self._timeouts.get(self._phase)
        if handler is not None:
            handler()

    # ----- the machine -----

    def _require(self, phase: Phase) -> None:
        if self._phase is not phase:
            raise RuntimeError(f"not in {phase.value}: {self._phase.value}")

    def _reset_stage(self) -> None:
        self._step: Optional[Step] = None
        self._stage: Optional[Stage] = None
        self._stage_index = 0
        self._sent: Optional[Tuple[TestPart, int]] = None
        self._confirmed_part: Optional[TestPart] = None
        self._acked_level: Optional[int] = None
        self._phase_at = 0.0
        self._run_until = 0.0
        self._rule: Optional[SensorRule] = None
        self._deadline = 0.0
        self._sensed = False
        self._passed = False
        self._passed_at = 0.0
        self._sense: Optional[Sense] = None
        self._watched: List[int] = []
        self._seen_on = False
        self._stage_at = 0.0
        self._arming = False

    def _level(self, stage: Stage) -> int:
        """The level to command now: a ramped stage starts at 0 and reaches its level in whole steps."""
        if stage.ramp_s is None:
            return stage.level
        done = min(WIPER_RAMP_STEPS, int((self._now - self._stage_at) / stage.ramp_s * WIPER_RAMP_STEPS))
        return stage.level * done // WIPER_RAMP_STEPS

    def _ramp(self) -> None:
        if self._stage.ramp_s is None:
            return
        command = (self._step.part, self._level(self._stage))
        if command != self._sent:
            self._command(*command)

    def _command(self, part: TestPart, level: int) -> None:
        self._link.set_test(part, level)
        self._sent = (part, level)

    def _record(self, result: Result) -> None:
        self._results[result.step] = result

    def _next_step(self) -> None:
        if not self._queue:
            self._finish()
            return
        self._step = self._queue.pop(0)
        self._stage_index = 0
        self._record(Result(self._step.id, Outcome.UNANSWERED))
        if self._step.confirm and self._step.id not in self._confirmed:
            self._phase = Phase.CONFIRM
            self._command(TestPart.NONE, 0)
            return
        self._begin_stage()

    def _begin_stage(self) -> None:
        step, stage = self._step, self._step.stages[self._stage_index]
        # The car prints "test: on" when its command changes, so a command that equals the last
        # acknowledged one (two sensor steps in a row) will not be answered again.
        self._stage, self._stage_at = stage, self._now
        already = self._sent == (step.part, self._level(stage)) and self._confirmed_part == step.part
        self._phase, self._phase_at = Phase.WAIT, self._now
        self._rule, self._sensed, self._passed = None, False, False
        self._watched = []
        self._command(step.part, self._level(stage))
        if already:
            self._acked(self._level(stage))

    def _acked(self, level: int) -> None:
        stage = self._stage
        self._acked_level = level
        self._phase_at = self._now
        if stage.hold_s is not None:
            self._phase, self._run_until = Phase.RUN, self._now + stage.hold_s
            self._watched = [] if self._sense is None or self._sense.pulses is None else [self._sense.pulses]
        elif stage.rule is not None:
            self._phase = Phase.SENSE
            self._rule = stage.rule()
            self._deadline = self._now + self._rule.window_s
        else:
            self._phase = Phase.ASK

    def _stage_passed(self) -> None:
        self._stage_index += 1
        if self._stage_index < len(self._step.stages):
            self._begin_stage()
            return
        self._record(Result(self._step.id, Outcome.PASS))
        self._next_step()

    def _end(self, outcome: Outcome, reason: str, detail: str = "") -> None:
        """The stage ends without a pass: the person sees why and decides to retry or go on."""
        self._record(Result(self._step.id, outcome, reason, detail))
        self._command(TestPart.NONE, 0)
        self._phase = Phase.FAILED
        _log.info("circuit check: %s %s %s %s", self._step.id, outcome.value, reason, detail)

    def _finish(self) -> None:
        self._link.clear_test()
        self._phase = Phase.RESULTS
        self._reset_stage()
        self._finished = self.results
        _log.info("circuit check done: %s", ", ".join(f"{r.step}={r.outcome.value}" for r in self.results))

    def _judge(self, verdict: Optional[Verdict]) -> None:
        if verdict is None:
            return
        if not verdict.ok:
            self._end(Outcome.FAIL, verdict.reason, verdict.detail)
            return
        self._record(Result(self._step.id, Outcome.PASS, detail=verdict.detail))
        self._passed, self._passed_at = True, self._now

    # ----- the car's lines -----

    def _on_test_on(self, event: TestOn) -> None:
        self._seen_on = True
        self._confirmed_part = event.part
        if self._phase is Phase.WAIT and event.part == self._step.part:
            self._acked(event.level)

    def _on_refused(self, event: TestRefused) -> None:
        if self._phase in IN_FLIGHT:
            self._end(Outcome.REFUSED, f"refused.{event.reason}")

    def _on_off(self, event: TestOff) -> None:
        # An "off" before the first "on" of this run is the end of an earlier check.
        self._confirmed_part = None
        if self._phase in IN_FLIGHT and self._seen_on:
            self._end(Outcome.REFUSED, "refused.ended")

    def _on_sense(self, event: Sense) -> None:
        self._sense = event
        self._sensed = True
        if self._phase is Phase.RUN and event.pulses is not None:
            self._watched.append(event.pulses)
        if self._phase is Phase.SENSE and not self._passed:
            self._rule.update(event, self._now)

    # ----- the timeouts -----

    def _wait_timeout(self) -> None:
        self._ramp()
        if self._now - self._phase_at > ACK_TIMEOUT_S:
            self._end(Outcome.REFUSED, "no_ack")

    def _run_timeout(self) -> None:
        if self._arming:
            # The ESC ignores the motor while it arms after power-up: the run is timed from its end.
            self._run_until = self._now + self._stage.hold_s
        if self._now < self._run_until:
            return
        self._command(TestPart.NONE, 0)
        self._judge_watch()
        self._phase = Phase.ASK

    def _judge_watch(self) -> None:
        watch = self._stage.watch
        if watch is None or len(self._watched) < 2:
            return
        rose = max(self._watched) > self._watched[0]
        self._record(Result(watch.step, Outcome.PASS if rose else Outcome.FAIL, "" if rose else watch.reason,
                            f"pulses {self._watched[0]} -> {max(self._watched)}"))

    def _sense_timeout(self) -> None:
        if self._passed:
            if self._now - self._passed_at >= PASS_HOLD_S:
                self._stage_passed()
            return
        if not self._sensed and self._now - self._phase_at > SENSE_TIMEOUT_S:
            self._end(Outcome.REFUSED, "no_sense")
            return
        self._judge(self._rule.verdict(self._now >= self._deadline))

    # ----- for the screen -----

    def view(self, env: Environment) -> Dict[str, object]:
        """Plain data for QML; texts are strings keys built from step ids, stage keys and reasons."""
        step, stage, phase = self._step, self._stage, self._phase
        running = self.active
        rows = [{**_result_map(r), "circuit": STEP_BY_ID[r.step].circuit, "also": list(STEP_BY_ID[r.step].also)}
                for r in self.results]
        view = {
            "phase": phase.value, "active": running, "blocker": blocker(env), "results": rows,
            "counts": {o.value: sum(r.outcome is o for r in self.results) for o in Outcome},
            "step": step.id if step else "", "stage": stage.key if stage else "",
            "stepNumber": 0, "stepCount": 0, "stageNumber": self._stage_index + 1,
            "stageCount": len(step.stages) if step else 0,
            "answers": list(stage.answers) if stage and stage.rule is None else [],
            "level": stage.level if stage else 0, "ackLevel": self._acked_level,
            "partNumber": int(step.part) if step else 0,
            "running": phase is Phase.RUN, "arming": phase is Phase.RUN and self._arming,
            "repeatable": bool(stage and (stage.hold_s or stage.ramp_s)),
            "sense": None, "remainingS": 0.0, "passed": self._passed,
            "failure": None,
        }
        if running:
            view["stepNumber"], view["stepCount"] = self._plan.index(step.id) + 1, len(self._plan)
        if self._rule is not None:
            view["sense"] = self._rule.progress()
            view["remainingS"] = max(0.0, self._deadline - self._now)
        if phase is Phase.FAILED:
            failure = self._results[step.id]
            view["failure"] = {**_result_map(failure), "circuit": step.circuit, "also": list(step.also)}
        return view


def _result_map(result: Result) -> Dict[str, object]:
    return {"step": result.step, "outcome": result.outcome.value, "reason": result.reason, "detail": result.detail}
