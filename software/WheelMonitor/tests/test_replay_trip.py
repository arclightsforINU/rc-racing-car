from datetime import datetime, timedelta

import pytest

from carlink.car_state import Gear, Status
from carlink.logger import CsvLogger
from carlink.protocol import NEUTRAL_CONTROLS
from carlink.replay import Player, RunError, list_runs, read_run
from carlink.trip import summarize
from helpers import make_state

ON = Status.IGNITION


def write_run(directory, states, step=0.05):
    start = datetime(2026, 12, 9, 10, 0, 0)
    stamps = iter(start + timedelta(seconds=i * step) for i in range(len(states)))
    logger = CsvLogger(directory, now=lambda: next(stamps))
    for state in states:
        logger.write(state, NEUTRAL_CONTROLS)
    logger.close()
    return logger.path


def test_a_logged_run_reads_back_identically(tmp_path):
    states = [make_state(seq=1, gear=Gear.P), make_state(seq=2, gear=Gear.R, status=ON | Status.REVERSE_LIGHT,
                                                          output=-12, rear_cm=40, battery_mv=7400, run_time_s=3),
              make_state(seq=3, speed_cm_s=55, front_cm=80, has_front_sonar=True, has_wheel_speed=True)]
    run = read_run(write_run(tmp_path, states))
    assert [s.state for s in run.samples] == states
    assert [s.t for s in run.samples] == [0.0, 0.05, 0.1]
    assert run.samples[1].controls == NEUTRAL_CONTROLS
    assert run.started == datetime(2026, 12, 9, 10, 0, 0)


def test_other_files_are_refused(tmp_path):
    path = tmp_path / "run_x.csv"
    path.write_text("a,b\n1,2\n")
    with pytest.raises(RunError):
        read_run(path)


def test_runs_are_listed_newest_first(tmp_path):
    for name in ("run_20261209_100000.csv", "run_20261209_120000.csv", "notes.csv",
                 "run_20261209_120000.frames.csv"):
        (tmp_path / name).write_text("")
    assert [p.name for p in list_runs(tmp_path)] == ["run_20261209_120000.csv", "run_20261209_100000.csv"]


def test_player_steps_through_time_and_stops_at_the_end(tmp_path):
    run = read_run(write_run(tmp_path, [make_state(seq=i) for i in range(5)]))
    player = Player(run)
    assert player.sample().state.seq == 0
    player.advance(1.0)
    assert player.position == 0.0
    player.playing, player.speed = True, 2.0
    player.advance(0.05)
    assert player.sample().state.seq == 2
    player.advance(10)
    assert player.sample().state.seq == 4 and not player.playing
    player.seek(-3)
    assert player.position == 0.0


class S:
    def __init__(self, t, state):
        self.t, self.state = t, state


def test_trip_summary_counts_time_shifts_and_warnings():
    samples = [S(0.0, make_state(gear=Gear.P, status=ON)),
               S(0.1, make_state(gear=Gear.FIRST, status=ON, output=20)),
               S(0.2, make_state(gear=Gear.FIRST, status=ON | Status.TIME_WARNING, output=25)),
               S(5.0, make_state(gear=Gear.R, status=ON | Status.TIME_WARNING, output=-10, rear_cm=30)),
               S(5.1, make_state(gear=Gear.R, status=ON, output=0, rear_cm=12))]
    trip = summarize(samples)
    assert trip.shifts == 2 and trip.warnings == 1
    assert (trip.max_forward_pct, trip.max_reverse_pct, trip.min_rear_cm) == (25, 10, 12)
    assert trip.duration_s == pytest.approx(0.3)  # the 4.8 s silence is not counted
    assert trip.moving_s == pytest.approx(0.2)
    assert trip.gear_s[Gear.P] == pytest.approx(0.1) and trip.gear_s[Gear.R] == pytest.approx(0.1)


def test_a_stage_2_trip_adds_distance_and_speeds_and_a_stage_1_trip_leaves_them_empty():
    def car(**fields):
        return make_state(gear=Gear.FIRST, status=ON, output=30, **fields)
    stage2 = summarize([S(0.0, car(speed_cm_s=40, has_wheel_speed=True)),
                        S(0.5, car(speed_cm_s=60, has_wheel_speed=True)),
                        S(1.0, car(speed_cm_s=0, has_wheel_speed=True))])
    assert stage2.distance_cm == pytest.approx(40 * 0.5 + 60 * 0.5)
    assert stage2.max_speed_cm_s == 60 and stage2.avg_speed_cm_s == pytest.approx(50.0)
    stage1 = summarize([S(0.0, car()), S(0.5, car())])
    assert (stage1.distance_cm, stage1.max_speed_cm_s, stage1.avg_speed_cm_s) == (None, None, None)
