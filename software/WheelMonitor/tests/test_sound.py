import pytest

from carlink.alerts import Level
from carlink.car_state import Gear, Status
from carlink.sound import DRIVE_SOUNDS, IDLE_REVS, REAR_STAGES, Drivetrain, SoundPlanner, rear_stage
from helpers import make_state

ON = Status.IGNITION


SILENT = (None, 0.0, 0.0, 0.0)


class Recorder:
    """Records the calls on an Audio; the drive voice, set on every update, only as the latest."""

    def __init__(self):
        self.calls = []
        self.drive = SILENT

    def play(self, name):
        self.calls.append(("play", name))

    def say(self, name):
        self.calls.append(("say", name))

    def start_loop(self, name):
        self.calls.append(("start", name))

    def stop_loop(self, name):
        self.calls.append(("stop", name))

    def set_volume(self, name, volume):
        self.calls.append(("volume", name, volume))

    def set_drive(self, voice, revs, load, volume):
        self.drive = (voice, revs, load, volume)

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
    planner = SoundPlanner(audio)
    audio.clear()
    return planner


def step(planner, state, now=0.0, horn=False, announce=()):
    planner.update(state, announce, horn, now)


def settled(planner, audio, state):
    """First state only sets the baseline: no edge sounds."""
    step(planner, state)
    audio.clear()


def test_first_state_is_a_baseline_without_edge_sounds(planner, audio):
    step(planner, make_state(status=ON | Status.EMERGENCY_BRAKE | Status.LEFT))
    assert audio.named("play") == []


@pytest.mark.parametrize("mode, start, stop", [
    ("engine", ["ready", "engine_start"], ["power_down", "engine_stop"]),
    ("electric", ["ready", "motor_start"], ["power_down", "motor_stop"]),
    ("electric_soft", ["ready", "motor_start_soft"], ["power_down", "motor_stop_soft"]),
    ("off", ["ready"], ["power_down"]),
])
def test_ignition_plays_the_chime_and_the_mode_layer_on_each_edge(audio, mode, start, stop):
    planner = SoundPlanner(audio, drive_sound=mode)
    settled(planner, audio, make_state())
    step(planner, make_state(status=ON))
    assert audio.named("play") == start
    audio.clear()
    step(planner, make_state(status=ON))
    assert audio.named("play") == []
    step(planner, make_state(status=Status(0)))
    assert audio.named("play") == stop


def test_shift_sound_on_gear_change(planner, audio):
    settled(planner, audio, make_state(status=ON, gear=Gear.P))
    step(planner, make_state(status=ON, gear=Gear.FIRST))
    assert audio.named("play") == ["shift"]
    audio.clear()
    step(planner, make_state(status=ON, gear=Gear.FIRST))
    assert audio.named("play") == []


def test_entering_reverse_adds_the_reverse_chime_and_leaving_it_does_not(planner, audio):
    settled(planner, audio, make_state(status=ON, gear=Gear.P))
    step(planner, make_state(status=ON, gear=Gear.R))
    assert audio.named("play") == ["shift", "reverse"]
    audio.clear()
    step(planner, make_state(status=ON, gear=Gear.R))
    step(planner, make_state(status=ON, gear=Gear.P))
    assert audio.named("play") == ["shift"]


@pytest.mark.parametrize("lamp", [Status.LEFT, Status.RIGHT])
def test_turn_signal_alternates_tick_and_tock_on_each_off_to_on_edge(planner, audio, lamp):
    settled(planner, audio, make_state(status=ON))
    for _ in range(4):
        step(planner, make_state(status=ON | lamp))
        step(planner, make_state(status=ON))
    assert audio.named("play") == ["turn_tick", "turn_tock"] * 2


def test_tick_tock_continue_across_left_and_right(planner, audio):
    settled(planner, audio, make_state(status=ON))
    for lamp in (Status.LEFT, Status.RIGHT, Status.LEFT):
        step(planner, make_state(status=ON | lamp))
        step(planner, make_state(status=ON))
    assert audio.named("play") == ["turn_tick", "turn_tock", "turn_tick"]


def test_other_lamp_changes_while_a_turn_lamp_stays_on_do_not_tick(planner, audio):
    settled(planner, audio, make_state(status=ON | Status.LEFT))
    step(planner, make_state(status=ON | Status.LEFT | Status.HEADLIGHT))
    step(planner, make_state(status=ON | Status.LEFT | Status.HEADLIGHT | Status.BRAKE_LIGHT))
    assert audio.named("play") == []


def test_hazard_blink_with_both_lamps_ticks_once(planner, audio):
    settled(planner, audio, make_state(status=ON))
    step(planner, make_state(status=ON | Status.LEFT | Status.RIGHT | Status.HAZARD))
    assert audio.named("play") == ["turn_tick"]
    step(planner, make_state(status=ON))
    step(planner, make_state(status=ON | Status.LEFT | Status.RIGHT | Status.HAZARD))
    assert audio.named("play") == ["turn_tick", "turn_tock"]


def test_hazard_bit_alone_does_not_tick(planner, audio):
    settled(planner, audio, make_state(status=ON))
    step(planner, make_state(status=ON | Status.HAZARD))
    assert audio.named("play") == []


def test_lasting_condition_does_not_replay_after_the_link_recovers(planner, audio):
    lasting = make_state(status=ON | Status.TIME_WARNING)
    settled(planner, audio, lasting)
    step(planner, None)
    audio.clear()
    step(planner, lasting)
    assert audio.named("play") == []


def test_horn_loops_while_held(planner, audio):
    step(planner, None, horn=True)
    step(planner, None, horn=True)
    step(planner, None, horn=False)
    assert audio.calls == [("start", "horn"), ("stop", "horn")]


def test_the_drive_voice_plays_only_with_ignition_and_a_live_car(planner, audio):
    step(planner, make_state(status=ON), now=0.0)
    step(planner, make_state(status=ON), now=2.0)
    assert audio.drive[0] == "electric" and audio.drive[3] > 0
    step(planner, None, now=2.1)
    assert audio.drive == SILENT
    audio.clear()
    step(planner, make_state(status=Status(0)), now=2.2)
    assert audio.named("play") == ["power_down", "motor_stop"] and audio.drive == SILENT
    assert audio.named("start") == [] and audio.named("stop") == [] and audio.named("volume") == []


@pytest.mark.parametrize("mode", ["electric", "electric_soft", "engine"])
def test_each_drive_sound_plays_its_own_voice_and_fades_it_in_under_the_start_sound(audio, mode):
    planner = SoundPlanner(audio, drive_sound=mode)
    fade = DRIVE_SOUNDS[mode].fade_in_s
    step(planner, make_state(status=ON), now=10.0)
    assert audio.drive[0] == mode and audio.drive[3] == 0.0
    step(planner, make_state(status=ON), now=10.0 + fade / 2)
    assert audio.drive[3] == pytest.approx(0.5)
    step(planner, make_state(status=ON), now=10.0 + fade + 1.0)
    assert audio.drive[3] == 1.0


def test_drive_sound_off_plays_no_voice(audio):
    planner = SoundPlanner(audio, drive_sound="off")
    audio.clear()
    step(planner, make_state(status=ON, output=20))
    assert audio.calls == [] and audio.drive[0] is None


def test_switching_the_drive_sound_while_driving_changes_the_voice_at_the_next_update(planner, audio):
    step(planner, make_state(status=ON), now=0.0)
    audio.clear()
    planner.set_drive_sound("engine")
    step(planner, make_state(status=ON), now=0.02)
    assert audio.drive[0] == "engine"
    planner.set_drive_sound("off")
    step(planner, make_state(status=ON), now=0.04)
    assert audio.drive[0] is None and audio.calls == []


def test_switching_the_drive_sound_while_parked_starts_nothing_and_applies_at_the_next_ignition(planner, audio):
    planner.set_drive_sound("engine")
    assert audio.calls == []
    settled(planner, audio, make_state())
    step(planner, make_state(status=ON))
    assert audio.named("play") == ["ready", "engine_start"] and audio.drive[0] == "engine"


def test_unknown_drive_sound_is_refused_and_changes_nothing(planner, audio):
    step(planner, make_state(status=ON))
    audio.clear()
    with pytest.raises(ValueError):
        planner.set_drive_sound("diesel")
    assert audio.calls == []


def drive_for(train, seconds, gear, output, start=0.0):
    """Feeds the drivetrain every 20 ms, as the program's tick does; returns the time at the end."""
    now = start
    for _ in range(round(seconds / 0.02)):
        now += 0.02
        train.update(make_state(gear=gear, output=output), now)
    return now


def test_from_a_standstill_first_revs_up_quicker_than_third_but_each_gear_peaks_higher_than_the_one_below():
    first, third = Drivetrain(), Drivetrain()
    drive_for(first, 1.0, Gear.FIRST, 50)
    drive_for(third, 1.0, Gear.THIRD, 100)
    assert first.revs(Gear.FIRST, True) > third.revs(Gear.THIRD, True)
    peaks = []
    for gear, cap in ((Gear.FIRST, 50), (Gear.SECOND, 71), (Gear.THIRD, 100)):     # a full max output
        train = Drivetrain()
        drive_for(train, 10.0, gear, cap)
        peaks.append(train.revs(gear, True))
    assert peaks == sorted(peaks) and peaks[0] < peaks[1] - 0.05 < peaks[2] - 0.1 and peaks[2] == pytest.approx(1.0)


def test_at_one_speed_an_upshift_drops_the_revs_and_a_downshift_raises_them():
    train = Drivetrain()
    drive_for(train, 2.0, Gear.SECOND, 71)     # fast enough that the speed, not the throttle's slip, sets the revs
    assert IDLE_REVS < train.revs(Gear.THIRD, True) < train.revs(Gear.SECOND, True) < train.revs(Gear.FIRST, True)


def test_letting_off_coasts_the_revs_down_and_p_idles_whatever_the_speed():
    train = Drivetrain()
    now = drive_for(train, 10.0, Gear.SECOND, 71)
    full = train.revs(Gear.SECOND, True)
    drive_for(train, 1.0, Gear.SECOND, 0, start=now)
    assert IDLE_REVS < train.revs(Gear.SECOND, True) < full
    assert train.revs(Gear.P, True) == IDLE_REVS


def test_pressing_the_throttle_lifts_the_revs_ahead_of_the_speed_and_harder_lifts_them_more():
    light, hard = Drivetrain(), Drivetrain()
    drive_for(light, 0.1, Gear.FIRST, 20)
    drive_for(hard, 0.1, Gear.FIRST, 50)
    assert IDLE_REVS + 0.15 < hard.revs(Gear.FIRST, True) and light.revs(Gear.FIRST, True) < hard.revs(Gear.FIRST, True)


def test_the_throttle_is_full_at_the_cap_the_potentiometer_leaves():
    train = Drivetrain()
    train.update(make_state(gear=Gear.SECOND, output=42, max_output_pct=60), 0.02)
    assert train.load == 1.0


def test_the_electric_motor_follows_the_speed_whatever_the_gear():
    train = Drivetrain()
    drive_for(train, 1.0, Gear.SECOND, 71)
    assert train.revs(Gear.FIRST, False) == train.revs(Gear.THIRD, False) > IDLE_REVS


def test_an_electric_motor_is_still_at_a_standstill_and_an_engine_idles():
    assert Drivetrain().revs(Gear.FIRST, False) == 0.0 and Drivetrain().revs(Gear.FIRST, True) == IDLE_REVS


def test_after_a_second_of_full_output_the_engine_revs_higher_in_first_than_in_third():
    def revs_after_a_second(gear, output):
        audio = Recorder()
        planner = SoundPlanner(audio, drive_sound="engine")
        for i in range(51):
            step(planner, make_state(status=ON, gear=gear, output=output), now=i * 0.02)
        return audio.drive[1]
    assert revs_after_a_second(Gear.FIRST, 50) > revs_after_a_second(Gear.THIRD, 100)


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
    assert set(audio.named("play")) <= {"shift", "reverse", "power_down", "motor_stop"} and audio.named("start") == []


@pytest.mark.parametrize("distance, sound", [
    (101, None), (100, "rear_beep_slow"), (61, "rear_beep_slow"),
    (60, "rear_beep_fast"), (31, "rear_beep_fast"), (30, "rear_tone"), (1, "rear_tone"), (0, "rear_tone")])
def test_rear_stage_boundaries_follow_the_drive_screen_zones(distance, sound):
    stage = rear_stage(distance)
    assert (stage.sound if stage else None) == sound


def test_rear_beeps_get_faster_in_each_stage_and_the_last_is_continuous():
    slow, fast, tone = rear_stage(100), rear_stage(60), rear_stage(30)
    assert slow.interval_s > fast.interval_s > 0 and tone.interval_s is None
    assert [stage.up_to_cm for stage in REAR_STAGES] == sorted(stage.up_to_cm for stage in REAR_STAGES)


@pytest.mark.parametrize("distance, sound", [(100, "rear_beep_slow"), (61, "rear_beep_slow"),
                                               (60, "rear_beep_fast"), (31, "rear_beep_fast")])
def test_a_beep_stage_plays_its_sound_in_the_planner(planner, audio, distance, sound):
    settled(planner, audio, reverse(150))
    step(planner, reverse(distance), now=10.0)
    assert audio.named("play") == [sound] and audio.named("start") == []


def test_rear_beeps_are_scheduled_by_the_stage_interval(planner, audio):
    settled(planner, audio, reverse(90))
    interval = rear_stage(90).interval_s
    step(planner, reverse(90), now=10.0)
    step(planner, reverse(90), now=10.0 + interval / 2)
    step(planner, reverse(90), now=10.0 + interval + 0.001)
    assert audio.named("play") == ["rear_beep_slow"] * 2


def test_rear_tone_is_continuous_at_30_cm_and_closer_and_stops_when_leaving(planner, audio):
    settled(planner, audio, reverse(50))
    step(planner, reverse(30), now=1.0)
    step(planner, reverse(5), now=1.1)
    assert audio.named("start") == ["rear_tone"]
    assert audio.named("play") == []
    step(planner, reverse(31), now=1.2)
    assert audio.named("stop") == ["rear_tone"] and audio.named("play") == ["rear_beep_fast"]


def test_close_silences_every_loop_and_the_drive_voice(planner, audio):
    step(planner, make_state(status=ON), horn=True)
    audio.clear()
    planner.close()
    assert set(audio.named("stop")) == {"horn"} and audio.drive == SILENT
    assert audio.calls[-1] == ("close",)


@pytest.mark.parametrize("bit", [Status.EMERGENCY_BRAKE, Status.TIME_STOP, Status.SIGNAL_LOST, Status.SENSOR_FAULT])
def test_status_bits_alone_make_no_alert_sound(planner, audio, bit):
    settled(planner, audio, make_state(status=ON))
    step(planner, make_state(status=ON | bit))
    assert audio.named("play") == []


def test_announced_levels_play_their_sound_once_per_tick(planner, audio):
    step(planner, None, announce=(Level.WARNING, Level.CAUTION))
    assert audio.named("play") == ["alert", "chime"]


@pytest.mark.parametrize("mode", ["engine", "electric"])
def test_volumes_scale_one_shots_by_master_and_the_drive_voice_by_both(audio, mode):
    planner = SoundPlanner(audio, master=0.5, engine=0.5, drive_sound=mode)
    assert all(("volume", name, 0.5) in audio.calls for name in ("horn", "alert", "startup", "ready", "rear_beep_slow"))
    step(planner, make_state(status=ON), now=0.0)
    step(planner, make_state(status=ON), now=5.0)     # faded in
    assert audio.drive[3] == 0.25


def test_startup_sound_plays_once_at_the_master_volume(audio):
    planner = SoundPlanner(audio, master=0.6)
    assert ("volume", "startup", 0.6) in audio.calls
    audio.clear()
    planner.startup()
    planner.startup()
    step(planner, make_state(status=ON))
    planner.startup()
    assert audio.named("play").count("startup") == 1 and audio.named("play")[0] == "startup"
    planner.set_volumes(0.0, 1.0)
    assert ("volume", "startup", 0.0) in audio.calls


def test_every_sound_has_a_volume_set_by_the_planner(audio):
    from carlink.sound import SOUND_NAMES
    SoundPlanner(audio)
    assert set(SOUND_NAMES) <= set(audio.named("volume"))


def test_touch_sounds_play_at_a_share_of_the_master_volume_and_can_be_switched_off(audio):
    from carlink.sound import UI_LEVEL, UI_SOUNDS
    planner = SoundPlanner(audio, master=0.8)
    assert ("volume", "ui_tap", 0.8 * UI_LEVEL) in audio.calls
    planner.touch("ui_tap")
    planner.set_touch(False)
    planner.touch("ui_select")
    assert audio.named("play") == ["ui_tap"]
    with pytest.raises(ValueError):
        planner.touch("horn")
    assert set(UI_SOUNDS) <= {call[1] for call in audio.calls if call[0] == "volume"}


def test_mute_silences_the_drive_and_touch_sounds_but_not_alerts(planner, audio):
    planner.set_muted(True)
    planner.update(make_state(status=ON, gear=Gear.FIRST, output=60), (Level.WARNING,), False, 1.0)
    planner.update(make_state(status=ON, gear=Gear.FIRST, output=60), (), False, 5.0)
    assert audio.drive[0] == "electric" and audio.drive[3] == 0
    assert "alert" in audio.named("play")
    audio.clear()
    planner.touch("ui_tap")
    assert audio.named("play") == []
    planner.set_muted(False)
    planner.touch("ui_tap")
    assert audio.named("play") == ["ui_tap"]


def test_enrolment_guidance_is_spoken_in_the_language_even_when_muted_and_other_prompts_stay_silent(audio):
    planner = SoundPlanner(audio, master=0.7)
    assert ("volume", "voice.ko.face.enroll.turn_left", 0.7) in audio.calls
    planner.set_muted(True)
    audio.clear()
    planner.speak("ko", "face.enroll.turn_left")
    planner.speak("en", "face.enroll.done")
    planner.speak("ko", "face.too_far")
    assert audio.named("say") == ["voice.ko.face.enroll.turn_left", "voice.en.face.enroll.done"]
    assert audio.named("play") == []


def test_a_gear_change_takes_the_throttle_off_briefly_then_it_comes_back():
    from carlink.sound import SHIFT_CUT_S
    train = Drivetrain()
    now = drive_for(train, 1.0, Gear.FIRST, 50)
    assert train.load == 1.0
    train.update(make_state(gear=Gear.SECOND, output=71), now + 0.02)
    assert train.load == 0.0
    drive_for(train, SHIFT_CUT_S + 0.1, Gear.SECOND, 71, start=now + 0.02)
    assert train.load == 1.0
