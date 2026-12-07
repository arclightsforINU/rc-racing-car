import pytest

from carlink.car_state import Gear, Status
from carlink.sound import (ENGINE_LAYERS, REAR_BEEPS, SoundPlanner, engine_revs, engine_volumes,
                           rear_beep)
from helpers import make_state

ON = Status.IGNITION


class Recorder:
    def __init__(self):
        self.calls = []

    def play(self, name):
        self.calls.append(("play", name))

    def start_loop(self, name):
        self.calls.append(("start", name))

    def stop_loop(self, name):
        self.calls.append(("stop", name))

    def set_volume(self, name, volume):
        self.calls.append(("volume", name, volume))

    def close(self):
        self.calls.append(("close",))

    def named(self, kind):
        return [call[1] for call in self.calls if call[0] == kind]

    def clear(self):
        self.calls.clear()


@pytest.fixture
def audio():
    return Recorder()


@pytest.fixture
def planner(audio):
    return SoundPlanner(audio)


def step(planner, state, now=0.0, horn=False, no_response=False):
    planner.update(state, no_response, horn, now)


def settled(planner, audio, state):
    """First state only sets the baseline: no edge sounds."""
    step(planner, state)
    audio.clear()


def test_first_state_is_a_baseline_without_edge_sounds(planner, audio):
    step(planner, make_state(status=ON | Status.EMERGENCY_BRAKE | Status.LEFT))
    assert audio.named("play") == []


def test_ignition_sound_on_rising_edge_only(planner, audio):
    settled(planner, audio, make_state())
    step(planner, make_state(status=ON))
    assert audio.named("play") == ["ignition"]
    audio.clear()
    step(planner, make_state(status=ON))
    assert audio.named("play") == []
    step(planner, make_state(status=Status(0)))
    assert audio.named("play") == []


def test_shift_sound_on_gear_change(planner, audio):
    settled(planner, audio, make_state(status=ON, gear=Gear.P))
    step(planner, make_state(status=ON, gear=Gear.FIRST))
    assert audio.named("play") == ["shift"]
    audio.clear()
    step(planner, make_state(status=ON, gear=Gear.FIRST))
    assert audio.named("play") == []


@pytest.mark.parametrize("lamp", [Status.LEFT, Status.RIGHT])
def test_turn_tick_on_each_off_to_on_edge(planner, audio, lamp):
    settled(planner, audio, make_state(status=ON))
    for _ in range(3):
        step(planner, make_state(status=ON | lamp))
        step(planner, make_state(status=ON))
    assert audio.named("play") == ["turn_tick"] * 3


def test_other_lamp_changes_while_a_turn_lamp_stays_on_do_not_tick(planner, audio):
    settled(planner, audio, make_state(status=ON | Status.LEFT))
    step(planner, make_state(status=ON | Status.LEFT | Status.HEADLIGHT))
    step(planner, make_state(status=ON | Status.LEFT | Status.HEADLIGHT | Status.BRAKE_LIGHT))
    assert audio.named("play") == []


def test_hazard_blink_with_both_lamps_ticks_once(planner, audio):
    settled(planner, audio, make_state(status=ON))
    step(planner, make_state(status=ON | Status.LEFT | Status.RIGHT | Status.HAZARD))
    assert audio.named("play") == ["turn_tick"]


def test_hazard_bit_alone_does_not_tick(planner, audio):
    settled(planner, audio, make_state(status=ON))
    step(planner, make_state(status=ON | Status.HAZARD))
    assert audio.named("play") == []


@pytest.mark.parametrize("bit", [Status.EMERGENCY_BRAKE, Status.BATTERY_WARNING, Status.BATTERY_STOP,
                                 Status.TIME_WARNING, Status.TIME_STOP])
def test_alert_once_on_rising_edge_of_each_alert_bit(planner, audio, bit):
    settled(planner, audio, make_state(status=ON))
    step(planner, make_state(status=ON | bit))
    step(planner, make_state(status=ON | bit))
    assert audio.named("play") == ["alert"]


@pytest.mark.parametrize("bit", [Status.SIGNAL_LOST, Status.SCHOOL_ZONE, Status.SENSOR_FAULT,
                                 Status.HEADLIGHT, Status.BRAKE_LIGHT])
def test_other_bits_make_no_alert(planner, audio, bit):
    settled(planner, audio, make_state(status=ON))
    step(planner, make_state(status=ON | bit))
    assert audio.named("play") == []


def test_two_alert_bits_at_once_make_one_alert(planner, audio):
    settled(planner, audio, make_state(status=ON))
    step(planner, make_state(status=ON | Status.BATTERY_WARNING | Status.TIME_WARNING))
    assert audio.named("play") == ["alert"]


def test_no_response_alerts_once_on_the_rising_edge(planner, audio):
    settled(planner, audio, make_state(status=ON))
    step(planner, None, no_response=True)
    step(planner, None, no_response=True)
    assert audio.named("play") == ["alert"]
    audio.clear()
    step(planner, make_state(status=ON))
    step(planner, None, no_response=True)
    assert audio.named("play") == ["alert"]


def test_no_response_before_any_frame_alerts(planner, audio):
    step(planner, None, no_response=True)
    assert audio.named("play") == ["alert"]


def test_lasting_condition_does_not_replay_after_the_link_recovers(planner, audio):
    lasting = make_state(status=ON | Status.TIME_WARNING)
    settled(planner, audio, lasting)
    step(planner, None, no_response=True)
    audio.clear()
    step(planner, lasting)
    assert audio.named("play") == []


def test_horn_loops_while_held(planner, audio):
    step(planner, None, horn=True)
    step(planner, None, horn=True)
    step(planner, None, horn=False)
    assert audio.calls == [("start", "horn"), ("stop", "horn")]


def test_engine_runs_only_with_ignition_and_a_live_car(planner, audio):
    step(planner, make_state(status=ON))
    assert audio.named("start") == list(ENGINE_LAYERS)
    audio.clear()
    step(planner, make_state(status=ON))
    assert audio.named("start") == [] and len(audio.named("volume")) == 3
    audio.clear()
    step(planner, None, no_response=True)
    assert audio.named("stop") == list(ENGINE_LAYERS)
    audio.clear()
    step(planner, make_state(status=Status(0)))
    assert audio.calls == []


def test_engine_revs_follow_output_relative_to_the_gear_cap():
    idle = engine_revs(make_state(gear=Gear.P, output=0))
    assert engine_revs(make_state(gear=Gear.FIRST, output=25)) == pytest.approx(1.0)
    assert engine_revs(make_state(gear=Gear.SECOND, output=25)) < 1.0
    assert engine_revs(make_state(gear=Gear.R, output=-30)) == pytest.approx(1.0)
    assert engine_revs(make_state(gear=Gear.THIRD, output=100)) == pytest.approx(1.0)
    assert idle < engine_revs(make_state(gear=Gear.FIRST, output=5))


def test_upshift_at_the_same_output_lowers_the_revs():
    assert engine_revs(make_state(gear=Gear.SECOND, output=25)) < engine_revs(
        make_state(gear=Gear.FIRST, output=25))


def test_engine_layers_crossfade_low_mid_high():
    low, mid, high = (engine_volumes(r) for r in (0.0, 0.5, 1.0))
    assert low["engine_low"] > 0 and low["engine_mid"] == 0 and low["engine_high"] == 0
    assert mid["engine_mid"] > 0 and mid["engine_low"] == 0 and mid["engine_high"] == 0
    assert high["engine_high"] > 0 and high["engine_low"] == 0 and high["engine_mid"] == 0
    assert all(0.0 <= v <= 1.0 for r in (0.0, 0.3, 0.5, 0.8, 1.0) for v in engine_volumes(r).values())


def reverse(rear, status=ON):
    return make_state(status=status, gear=Gear.R, rear_cm=rear)


def test_rear_warning_is_silent_beyond_100_cm_and_without_distance(planner, audio):
    settled(planner, audio, reverse(150))
    for rear in (101, 150, None):
        step(planner, reverse(rear))
    assert [c for c in audio.calls if c[0] in ("play", "start")] == []


def test_rear_warning_only_in_reverse_with_ignition(planner, audio):
    settled(planner, audio, make_state(status=ON, gear=Gear.FIRST, rear_cm=30))
    step(planner, make_state(status=ON, gear=Gear.FIRST, rear_cm=30), now=1)
    step(planner, reverse(30, status=Status(0)), now=2)
    assert set(audio.named("play")) <= {"shift"}


def test_rear_beeps_get_faster_and_higher_when_closer():
    far_sound, far_interval = rear_beep(100)
    near_sound, near_interval = rear_beep(21)
    assert far_interval > near_interval
    assert REAR_BEEPS.index(far_sound) < REAR_BEEPS.index(near_sound)
    sounds = [rear_beep(d)[0] for d in range(100, 20, -1)]
    indexes = [REAR_BEEPS.index(s) for s in sounds]
    assert indexes == sorted(indexes) and set(indexes) == {0, 1, 2, 3}
    intervals = [rear_beep(d)[1] for d in range(100, 20, -1)]
    assert intervals == sorted(intervals, reverse=True)


def test_rear_beeps_are_scheduled_by_the_interval(planner, audio):
    settled(planner, audio, reverse(90))
    interval = rear_beep(90)[1]
    step(planner, reverse(90), now=10.0)
    step(planner, reverse(90), now=10.0 + interval / 2)
    step(planner, reverse(90), now=10.0 + interval + 0.001)
    assert audio.named("play") == [rear_beep(90)[0]] * 2


def test_rear_tone_is_continuous_inside_20_cm_and_stops_when_leaving(planner, audio):
    settled(planner, audio, reverse(50))
    step(planner, reverse(20), now=1.0)
    step(planner, reverse(5), now=1.1)
    assert audio.named("start") == ["rear_tone"]
    assert audio.named("play") == []
    step(planner, reverse(60), now=1.2)
    assert audio.named("stop") == ["rear_tone"]


def test_exactly_20_cm_is_continuous_and_21_is_a_beep(planner, audio):
    settled(planner, audio, reverse(50))
    step(planner, reverse(21), now=1.0)
    assert audio.named("play") == ["rear_beep_4"] and audio.named("start") == []


def test_close_silences_every_loop(planner, audio):
    step(planner, make_state(status=ON), horn=True)
    audio.clear()
    planner.close()
    assert set(audio.named("stop")) == set(ENGINE_LAYERS) | {"horn"}
    assert audio.calls[-1] == ("close",)
