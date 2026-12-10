import threading
import time

import numpy as np

from faceid import greeter
from faceid.greeter import ABSENT_S, VOTES_NEEDED, VOTE_WINDOW, Greeter, Sightings
from faceid.observation import Observation, Pose


def test_a_person_is_greeted_after_enough_agreeing_looks_and_once_while_in_sight():
    seen = Sightings()
    looks = ["ada", None, "bo", "ada", "ada", "ada", "ada"]
    assert [seen.see(user, float(t)) for t, user in enumerate(looks)] == [None] * 4 + ["ada", None, None]


def test_scattered_matches_never_reach_the_vote():
    seen = Sightings()
    looks = (["ada"] + [None] * (VOTE_WINDOW - 1)) * 4
    assert all(seen.see(user, float(t)) is None for t, user in enumerate(looks))


def test_a_person_back_after_being_away_is_greeted_again():
    seen = Sightings()
    for t in range(VOTES_NEEDED):
        seen.see("ada", float(t))
    assert seen.see("ada", VOTES_NEEDED + ABSENT_S / 2) is None
    back = VOTES_NEEDED + ABSENT_S / 2 + ABSENT_S + 1
    assert seen.see("ada", back) == "ada"


class ScriptedEngine:
    """Every frame shows the face whose template is the frame's first pixel value as a one-hot."""

    def analyse(self, frame):
        template = np.zeros(4, dtype=np.float32)
        template[int(frame[0, 0, 0])] = 1.0
        return Observation((0.3, 0.3, 0.3, 0.3), (), Pose(0.0, 0.0), "", template)


def test_the_greeter_reports_an_enrolled_face_from_new_frames_only(monkeypatch):
    monkeypatch.setattr(greeter, "SPOT_EVERY_S", 0.001)
    counter = iter(range(10_000))
    frame = np.zeros((2, 2, 3), dtype=np.uint8)
    lock = threading.Lock()

    def frames():
        with lock:
            return frame, next(counter)

    enrolled = {"ada": [np.array([1, 0, 0, 0], dtype=np.float32)], "bo": [np.array([0, 1, 0, 0], dtype=np.float32)]}
    spotter = Greeter(ScriptedEngine(), time.monotonic)
    spotter.start(frames, enrolled)
    try:
        deadline = time.monotonic() + 2
        due = []
        while not due and time.monotonic() < deadline:
            due = spotter.take()
            time.sleep(0.005)
        assert due == ["ada"]
        time.sleep(0.05)
        assert spotter.take() == []
    finally:
        spotter.stop()


def test_a_still_picture_counts_as_one_look(monkeypatch):
    monkeypatch.setattr(greeter, "SPOT_EVERY_S", 0.001)
    frame = np.zeros((2, 2, 3), dtype=np.uint8)
    spotter = Greeter(ScriptedEngine(), time.monotonic)
    spotter.start(lambda: (frame, 7), {"ada": [np.array([1, 0, 0, 0], dtype=np.float32)]})
    time.sleep(0.1)
    spotter.stop()
    assert spotter.take() == []
