import re
from pathlib import Path

import pytest

from bench_car import BenchCar
from carlink import circuit
from carlink.car_state import Gear, Limit, Status
from carlink.circuit import (CircuitCheck, DistanceBand, Environment, LightDrop, Outcome, Phase, PotSweep, Sense,
                             TestOff, TestOn, TestRefused, parse_bench_line)
from carlink.link import Link
from carlink.protocol import NEUTRAL_CONTROLS, TestPart, encode_control, encode_test
from helpers import FakeClock, make_state, needs_sketch, sketch_text

ROOT = Path(__file__).resolve().parents[1]


# ---------- frame and console lines ----------

def test_test_frame_bytes():
    assert encode_test(TestPart.STEER, 50) == bytes([0xAA, 0x57, 7, 50, 0, 0, 0, 0, 0, 0, 0, 7 ^ 50, 0x55, 0xAA])
    assert encode_test(TestPart.NONE, 0) == bytes([0xAA, 0x57, 0, 0] + [0] * 7 + [0, 0x55, 0xAA])
    assert encode_test(TestPart.LCD, 100)[2:4] == bytes([10, 100])


@pytest.mark.parametrize("level", [-1, 101])
def test_test_frame_refuses_a_level_the_car_ignores(level):
    with pytest.raises(ValueError):
        encode_test(TestPart.TAIL, level)


@needs_sketch
def test_the_enum_matches_the_car_sketch():
    source = sketch_text("car_types.h")
    body = re.search(r"enum TestPart : uint8_t \{(.*?)\};", source, re.S)
    names = re.findall(r"^\s*TEST_(\w+)", body.group(1), re.M)
    assert names[-1] == "PART_COUNT"
    assert {name: value for value, name in enumerate(names[:-1])} == {p.name: int(p) for p in TestPart}


def test_console_lines_parse():
    assert parse_bench_line("test: on 1 100") == TestOn(TestPart.HEADLIGHT, 100)
    assert parse_bench_line("test: on 9 15") == TestOn(TestPart.ESC, 15)
    assert parse_bench_line("test: refused gear") == TestRefused("gear")
    assert parse_bench_line("test: off") == TestOff()
    assert parse_bench_line("sense: pot=512 light=40 rear=- front=x pulses=x") == Sense(512, 40, None, None, None)
    assert parse_bench_line("sense: pot=0 light=1023 rear=12 front=-  pulses=3") is None   # two spaces
    assert parse_bench_line("sense: pot=0 light=1023 rear=12 front=- pulses=3") == Sense(0, 1023, 12, None, 3)


@pytest.mark.parametrize("text", ["test: refused sunshine", "test: on headlight 5", "test: on 11 5", "test: on", "RC-CAR 1", "lcd: none", ""])
def test_other_lines_are_not_events(text):
    assert parse_bench_line(text) is None


# ---------- sensor rules (boundaries are inclusive) ----------

def sense(pot=500, light=500, rear=None, front=None, pulses=None):
    return Sense(pot, light, rear, front, pulses)


def feed_rule(rule, values, field="pot", start=0.0, step=0.2):
    for i, value in enumerate(values):
        rule.update(sense(**{field: value}), start + i * step)
    return rule


@pytest.mark.parametrize("low, high, ok", [(50, 970, True), (51, 970, False), (50, 969, False), (0, 1023, True)])
def test_pot_must_reach_both_ends(low, high, ok):
    verdict = feed_rule(PotSweep(), [500, low, 500, high]).verdict(expired=False)
    assert (verdict is not None and verdict.ok) is ok


def test_pot_reasons_at_expiry():
    assert feed_rule(PotSweep(), [500, 510]).verdict(False) is None
    assert feed_rule(PotSweep(), [500, 510]).verdict(True).reason == "pot.unmoved"
    assert feed_rule(PotSweep(), [500, 10]).verdict(True).reason == "pot.high_end"
    assert feed_rule(PotSweep(), [500, 1000]).verdict(True).reason == "pot.low_end"


def light_rule(baseline, later, covered_at=2.0):
    rule = feed_rule(LightDrop(), [baseline] * 8, "light")     # 0 .. 1.4 s: baseline
    for i, value in enumerate(later):
        rule.update(sense(light=value), covered_at + i * 0.2)
    return rule


@pytest.mark.parametrize("covered, ok", [(70, True), (71, False), (0, True)])
def test_light_must_drop_by_thirty_percent(covered, ok):
    verdict = light_rule(100, [100, covered]).verdict(expired=False)
    assert (verdict is not None and verdict.ok) is ok


def test_light_is_not_judged_during_the_baseline():
    rule = feed_rule(LightDrop(), [100, 10, 10], "light")
    assert rule.verdict(False) is None and rule.progress()["measuring"] is True


@pytest.mark.parametrize("values, reason", [([0, 5, 3], "light.stuck_low"), ([1018, 1023], "light.stuck_high"),
                                            ([600, 590], "light.no_drop"), ([6, 6], "light.no_drop"),
                                            ([1017, 1023], "light.no_drop")])
def test_light_stuck_readings_name_the_divider_fault(values, reason):
    rule = feed_rule(LightDrop(), [values[0]] * 8, "light")
    for i, value in enumerate(values):
        rule.update(sense(light=value), 2.0 + i * 0.2)
    assert rule.verdict(True).reason == reason


def test_light_baseline_at_the_bottom_of_the_scale_never_passes():
    rule = light_rule(4, [0, 0])
    assert rule.verdict(False) is None


@pytest.mark.parametrize("cm, ok", [(4, False), (5, True), (30, True), (31, False)])
def test_sonar_band(cm, ok):
    rule = feed_rule(DistanceBand("rear", "rear_cm"), [None, cm], "rear")
    verdict = rule.verdict(expired=False)
    assert (verdict is not None and verdict.ok) is ok
    assert ok or rule.verdict(True).reason == "rear.out_of_band"


def test_sonar_without_any_echo_points_at_the_wiring():
    rule = feed_rule(DistanceBand("front", "front_cm"), [None, None], "front")
    assert rule.verdict(True).reason == "front.no_echo"


def test_every_reason_a_rule_gives_is_declared():
    cases = [(feed_rule(PotSweep(), [500]), None), (feed_rule(LightDrop(), [1023] * 3, "light"), None),
             (feed_rule(DistanceBand("rear", "rear_cm"), [None], "rear"), None)]
    for rule, _ in cases:
        assert rule.verdict(True).reason in rule.reasons


# ---------- the session ----------

class FakeLink:
    def __init__(self):
        self.calls = []

    def set_test(self, part, level):
        self.calls.append((part, level))

    def clear_test(self):
        self.calls.append(None)

    @property
    def command(self):
        return next((c for c in reversed(self.calls) if c is not None), None) if self.calls[-1:] != [None] else None


PARKED = make_state(gear=Gear.P, status=Status(0))
ENV = Environment(live=True, state=PARKED, signed_in=True)


class Bench:
    """A CircuitCheck on a fake link with a manual clock; say() delivers console lines."""

    def __init__(self, env=ENV):
        self.link, self.now, self.env = FakeLink(), 100.0, env
        self.check = CircuitCheck(self.link)
        self.tick()   # the owner ticks all the time, so the check knows the time before it starts

    def tick(self, *lines, dt=0.02):
        self.now += dt
        self.check.tick(self.now, self.env, [(self.now, line) for line in lines])

    def wait(self, seconds):
        for _ in range(round(seconds / 0.1)):
            self.tick(dt=0.1)

    def ack(self):
        part, level = self.link.command
        self.tick(f"test: on {int(part)} {level}")


def run_to(bench, step_id):
    """Passes every step before step_id by answering yes."""
    bench.check.start(bench.env)
    while bench.check.view(bench.env)["step"] != step_id:
        view = bench.check.view(bench.env)
        assert view["phase"] in ("wait", "ask"), view["phase"]
        bench.ack() if view["phase"] == "wait" else bench.check.answer("yes")
        if bench.check.phase is Phase.SENSE:
            raise AssertionError("sensor step before " + step_id)


def test_the_steps_in_their_fixed_order():
    assert [s.id for s in circuit.STEPS if s.stages and not s.needs] == [
        "lcd", "headlight", "tail", "turn_left", "turn_right", "reverse_light", "buzzer", "steer", "wiper", "pot",
        "light", "rear_sonar", "esc"]
    assert circuit.STEPS[-2].id == "esc" and circuit.STEPS[-2].confirm


def test_a_yes_goes_on_after_the_car_acknowledges():
    bench = Bench()
    bench.check.start(ENV)
    assert bench.link.calls == [(TestPart.LCD, 100)] and bench.check.phase is Phase.WAIT
    bench.ack()
    view = bench.check.view(ENV)
    assert view["phase"] == "ask" and view["ackLevel"] == 100 and view["answers"] == ["yes", "no"]
    bench.check.answer("yes")
    assert bench.check.result("lcd").outcome is Outcome.PASS
    assert bench.link.calls[-1] == (TestPart.HEADLIGHT, 100)


def test_a_no_is_a_failure_naming_its_reason_and_circuit():
    bench = Bench()
    run_to(bench, "headlight")
    bench.ack()
    bench.check.answer("no")
    view = bench.check.view(ENV)
    assert view["phase"] == "failed"
    assert view["failure"]["reason"] == "headlight.no" and view["failure"]["circuit"] == "head"
    assert view["failure"]["also"] == ["gnd"]
    assert bench.link.calls[-1] == (TestPart.NONE, 0)


def test_tail_asks_dim_then_bright_and_steer_offers_reversed_at_the_ends():
    bench = Bench()
    run_to(bench, "tail")
    bench.ack()
    assert bench.check.view(ENV)["stage"] == "tail.dim" and bench.link.command == (TestPart.TAIL, 20)
    bench.check.answer("yes")
    bench.ack()
    assert bench.check.view(ENV)["stage"] == "tail.bright" and bench.link.command == (TestPart.TAIL, 100)
    bench.check.answer("yes")
    assert bench.check.result("tail").outcome is Outcome.PASS
    run_to_steer = Bench()
    run_to(run_to_steer, "steer")
    answers = []
    for _ in range(3):
        run_to_steer.ack()
        answers.append(run_to_steer.check.view(ENV)["answers"])
        run_to_steer.check.answer("yes")
    assert answers == [["yes", "no", "reversed"], ["yes", "no"], ["yes", "no", "reversed"]]
    assert [c for c in run_to_steer.link.calls if c and c[0] is TestPart.STEER] == [
        (TestPart.STEER, 0), (TestPart.STEER, 50), (TestPart.STEER, 100)]


def test_reversed_is_its_own_reason():
    bench = Bench()
    run_to(bench, "steer")
    bench.ack()
    bench.check.answer("reversed")
    assert bench.check.result("steer").reason == "steer.left.reversed"
    with pytest.raises(RuntimeError):
        bench.check.answer("yes")


def test_an_answer_the_stage_does_not_offer_is_refused():
    bench = Bench()
    bench.check.start(ENV)
    bench.ack()
    with pytest.raises(ValueError):
        bench.check.answer("reversed")


def test_no_acknowledgement_is_not_a_part_fault():
    bench = Bench()
    bench.check.start(ENV)
    bench.wait(circuit.ACK_TIMEOUT_S + 0.3)
    result = bench.check.result("lcd")
    assert (result.outcome, result.reason) == (Outcome.REFUSED, "no_ack") and bench.check.phase is Phase.FAILED


@pytest.mark.parametrize("reason", ["ignition", "gear", "link"])
def test_the_cars_refusal_is_its_own_result(reason):
    bench = Bench()
    bench.check.start(ENV)
    bench.tick(f"test: refused {reason}")
    result = bench.check.result("lcd")
    assert (result.outcome, result.reason) == (Outcome.REFUSED, f"refused.{reason}")


def test_a_refusal_while_a_question_is_open_ends_it():
    bench = Bench()
    bench.check.start(ENV)
    bench.ack()
    bench.tick("test: refused gear")
    assert bench.check.phase is Phase.FAILED


def test_the_car_leaving_test_mode_ends_the_stage_but_an_old_off_does_not():
    bench = Bench()
    bench.check.start(ENV)
    bench.tick("test: off")
    assert bench.check.phase is Phase.WAIT
    bench.ack()
    bench.tick("test: off")
    assert bench.check.result("lcd").reason == "refused.ended"


def test_retry_and_next_after_a_failure():
    bench = Bench()
    bench.check.start(ENV)
    bench.ack()
    bench.check.answer("no")
    bench.check.retry()
    assert bench.check.phase is Phase.WAIT and bench.check.result("lcd").outcome is Outcome.UNANSWERED
    bench.ack()
    bench.check.answer("no")
    bench.check.next()
    assert bench.link.calls[-1] == (TestPart.HEADLIGHT, 100)
    assert bench.check.result("lcd").outcome is Outcome.FAIL


def test_skip_and_abort():
    bench = Bench()
    bench.check.start(ENV)
    bench.check.skip()
    assert bench.check.result("lcd").outcome is Outcome.SKIPPED
    bench.check.abort()
    assert bench.link.calls[-1] is None and not bench.check.active
    assert bench.check.result("headlight").outcome is Outcome.UNANSWERED
    bench.check.abort()   # a second one is harmless


def test_the_check_ends_when_the_entry_rules_stop_holding():
    bench = Bench()
    bench.check.start(ENV)
    bench.env = Environment(live=True, state=make_state(gear=Gear.P, status=Status.IGNITION), signed_in=True)
    bench.tick()
    assert bench.check.result("lcd").reason == "refused.ignition"


@pytest.mark.parametrize("env, why", [
    (Environment(False, PARKED, True), "replay"),
    (Environment(True, None, True), "silent"),
    (Environment(True, PARKED, False), "session"),
    (Environment(True, make_state(gear=Gear.P, status=Status.IGNITION), True), "ignition"),
    (Environment(True, make_state(gear=Gear.FIRST, status=Status(0)), True), "gear"),
    (ENV, "")])
def test_entry_rules(env, why):
    assert circuit.blocker(env) == why
    if why:
        with pytest.raises(PermissionError, match=why):
            CircuitCheck(FakeLink()).start(env)


def run_sensor(bench, lines_for, seconds):
    for _ in range(round(seconds / 0.2)):
        bench.tick(lines_for(bench.now), dt=0.2)


def pass_current(bench):
    """Gets the open step through with the answer or readings that pass it."""
    phase = bench.check.phase
    if phase is Phase.WAIT:
        bench.ack()
    elif phase is Phase.ASK:
        bench.check.answer("yes")
    elif phase is Phase.CONFIRM:
        bench.check.confirm()
    elif phase is Phase.SENSE:
        step = bench.check.view(bench.env)["step"]
        field, values = {"pot": ("pot", [30, 990]), "light": ("light", [500] * 9 + [100]),
                         "rear_sonar": ("rear", [20]), "front_sonar": ("front", [20])}[step]
        for value in values:
            fields = {**dict(pot=500, light=500, rear="-", front="x", pulses="x"), field: value}
            bench.tick("sense: " + " ".join(f"{k}={v}" for k, v in fields.items()), dt=0.2)
        bench.wait(circuit.PASS_HOLD_S + 0.2)
    else:
        raise AssertionError(phase)


def at_step(step_id, env=ENV):
    bench = Bench(env)
    bench.check.start(env)
    while bench.check.view(env)["step"] != step_id:
        pass_current(bench)
    return bench


def test_the_pot_step_passes_by_itself_and_goes_on():
    bench = at_step("pot")
    bench.ack()
    assert bench.check.phase is Phase.SENSE
    for pot in (500, 30, 800, 990):
        bench.tick(f"sense: pot={pot} light=500 rear=- front=x pulses=x", dt=0.2)
    assert bench.check.result("pot").outcome is Outcome.PASS and bench.check.view(ENV)["passed"] is True
    bench.wait(circuit.PASS_HOLD_S + 0.2)
    assert bench.check.view(ENV)["step"] == "light"


def test_two_sensor_steps_in_a_row_need_no_second_acknowledgement():
    bench = at_step("pot")
    bench.ack()
    for pot in (30, 990):
        bench.tick(f"sense: pot={pot} light=500 rear=- front=x pulses=x", dt=0.2)
    bench.wait(circuit.PASS_HOLD_S + 0.2)
    assert bench.check.phase is Phase.SENSE and bench.check.view(ENV)["step"] == "light"


def test_a_sensor_step_times_out_with_a_reason_and_the_person_can_judge_early():
    bench = at_step("pot")
    bench.ack()
    run_sensor(bench, lambda t: "sense: pot=500 light=500 rear=- front=x pulses=x", 3)
    bench.check.judge()
    assert bench.check.result("pot").reason == "pot.unmoved" and bench.check.phase is Phase.FAILED
    other = at_step("pot")
    other.ack()
    run_sensor(other, lambda t: "sense: pot=500 light=500 rear=- front=x pulses=x", circuit.POT_WINDOW_S + 1)
    assert other.check.result("pot").reason == "pot.unmoved"


def test_a_car_that_acknowledges_but_sends_no_readings_is_not_blamed_on_the_part():
    bench = at_step("rear_sonar")
    bench.ack()
    bench.wait(circuit.SENSE_TIMEOUT_S + 0.3)
    assert bench.check.result("rear_sonar").reason == "no_sense"


def test_rear_sonar_with_no_echo_all_the_time():
    bench = at_step("rear_sonar")
    bench.ack()
    run_sensor(bench, lambda t: "sense: pot=500 light=500 rear=- front=x pulses=x", circuit.SONAR_WINDOW_S + 1)
    result = bench.check.result("rear_sonar")
    assert (result.outcome, result.reason) == (Outcome.FAIL, "rear.no_echo")
    assert bench.check.view(ENV)["failure"]["circuit"] == "sonar"


def esc_bench(env=ENV):
    bench = at_step("esc", env)
    assert bench.check.phase is Phase.CONFIRM
    return bench


def test_esc_waits_for_the_wheels_lifted_and_runs_briefly():
    bench = esc_bench()
    assert bench.check.phase is Phase.CONFIRM and bench.link.command == (TestPart.NONE, 0)
    bench.check.confirm()
    assert bench.link.command == (TestPart.ESC, circuit.ESC_TEST_PERCENT)
    bench.ack()
    assert bench.check.phase is Phase.RUN
    bench.wait(circuit.ESC_RUN_S + 0.2)
    assert bench.check.phase is Phase.ASK and bench.link.command == (TestPart.NONE, 0)
    assert bench.check.view(ENV)["answers"] == ["yes", "no", "reversed"]
    bench.check.answer("yes")
    assert bench.check.result("esc").outcome is Outcome.PASS and bench.check.phase is Phase.RESULTS


def test_declining_the_lift_skips_the_esc():
    bench = esc_bench()
    bench.check.skip()
    assert bench.check.result("esc").outcome is Outcome.SKIPPED and bench.check.phase is Phase.RESULTS
    assert bench.link.calls[-1] is None


def test_wheel_pulses_must_rise_while_the_esc_runs():
    fitted = Environment(True, make_state(gear=Gear.P, status=Status(0), has_wheel_speed=True), True)
    for pulses, outcome in (((0, 3, 9, 15), Outcome.PASS), ((0, 0, 0, 0), Outcome.FAIL)):
        bench = esc_bench(fitted)
        bench.check.confirm()
        bench.ack()
        for count in pulses:
            bench.tick(f"sense: pot=500 light=500 rear=- front=x pulses={count}", dt=0.2)
        bench.wait(circuit.ESC_RUN_S)
        bench.check.answer("yes")
        assert bench.check.result("wheel_speed").outcome is outcome
        assert bench.check.result("esc").outcome is Outcome.PASS


def test_stage_2_parts_are_in_the_run_only_when_the_car_reports_them():
    plain = Bench()
    plain.check.start(ENV)
    assert [r.step for r in plain.check.results] == [s.id for s in circuit.STEPS if not s.needs]
    with_front = Environment(True, make_state(gear=Gear.P, status=Status(0), has_front_sonar=True), True)
    both = Bench(with_front)
    both.check.start(with_front)
    assert "front_sonar" in [r.step for r in both.check.results]


def test_rerunning_one_step_leaves_the_others_and_ends_at_the_results():
    bench = Bench()
    bench.check.start(ENV)
    bench.check.abort()
    bench.check.start(ENV)
    while bench.check.phase is not Phase.RESULTS:
        phase = bench.check.phase
        if phase is Phase.WAIT:
            bench.ack()
        elif phase is Phase.ASK:
            bench.check.answer("no" if bench.check.view(ENV)["step"] == "buzzer" else "yes")
        elif phase is Phase.FAILED:
            bench.check.next()
        elif phase is Phase.SENSE:
            pass_current(bench)
        elif phase is Phase.CONFIRM:
            bench.check.skip()
        else:
            raise AssertionError(phase)
    assert bench.check.result("buzzer").outcome is Outcome.FAIL
    assert bench.check.take_finished() is not None and bench.check.take_finished() is None
    bench.check.start(ENV, only="buzzer")
    assert bench.check.view(ENV)["stepCount"] == 1
    bench.ack()
    bench.check.answer("yes")
    assert bench.check.phase is Phase.RESULTS
    assert bench.check.result("buzzer").outcome is Outcome.PASS and bench.check.result("esc").outcome is Outcome.SKIPPED
    with pytest.raises(ValueError):
        bench.check.start(ENV, only="nonsense")


def test_every_screen_text_exists_in_both_languages():
    import sys
    sys.path.insert(0, str(ROOT / "app"))
    import strings
    text = strings.load()
    for language in ("ko", "en"):
        assert circuit.text_keys() <= set(text[language])


# ---------- the link ----------

def test_the_link_sends_the_test_frame_every_tick_and_keeps_the_readings_out_of_the_console():
    clock = FakeClock()
    car = BenchCar(lambda t: dict(pot=1, light=2, rear=None, front="x", pulses="x"), clock=clock)
    link = Link(open_port=lambda device: car, clock=clock)
    link._begin("COM9", 0.02)
    link.set_test(TestPart.TAIL, 20)
    for _ in range(40):
        clock.advance(0.02)
        link.send((0x8000, 0, 0, 0, 0xFFFF))
        link._step()
    assert car.frames == 40 and car.command == (2, 20)
    lines = [text for _, text in link.take_bench()]
    assert lines[0] == "test: on 2 20" and sum(l.startswith("sense: ") for l in lines) >= 3
    assert link.take_bench() == ()
    assert not any("test:" in text or "sense:" in text for _, text in link.snapshot().console)
    link.clear_test()
    clock.advance(0.02)
    link._step()
    assert car.frames == 40
    link.set_test(TestPart.LCD, 100)
    link.disconnect()
    assert link._test_frame == b""


def test_each_link_tick_carries_a_control_frame_before_the_test_frame():
    clock = FakeClock()
    car = BenchCar(lambda t: dict(pot=1, light=2, rear=None, front="x", pulses="x"), clock=clock)
    link = Link(open_port=lambda device: car, clock=clock)
    link._begin("COM9", 0.02)
    link.set_test(TestPart.NONE, 0)
    written = []
    car.write = lambda data: written.append(bytes(data)) or len(data)
    link._step()
    assert written == [encode_control(NEUTRAL_CONTROLS) + encode_test(TestPart.NONE, 0)]


def test_the_wiper_level_is_raised_in_steps_not_jumped():
    bench = at_step("wiper")
    levels = [bench.link.command[1]]
    bench.ack()
    for _ in range(round((circuit.WIPER_RAMP_S + 0.3) / 0.02)):
        bench.tick()
        if bench.link.command[1] != levels[-1]:
            levels.append(bench.link.command[1])
    assert levels == [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    assert bench.check.view(ENV)["repeatable"] is True
    bench.check.repeat()
    assert bench.link.command == (TestPart.WIPER, 0)


def test_the_esc_run_is_timed_from_the_end_of_arming():
    arming = Environment(True, make_state(gear=Gear.P, status=Status(0), limit=Limit.ARMING), True)
    bench = esc_bench()
    bench.check.confirm()
    bench.ack()
    bench.env = arming
    bench.wait(circuit.ESC_RUN_S * 2)
    assert bench.check.phase is Phase.RUN and bench.check.view(arming)["arming"] is True
    bench.env = ENV
    bench.wait(circuit.ESC_RUN_S + 0.3)
    assert bench.check.phase is Phase.ASK
