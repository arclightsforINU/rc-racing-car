"""Greets registered people the car camera sees (stage 2).

A worker thread looks at the newest car-camera frame a few times a second. A person is reported
once they were recognised in most of the recent looks, and again only after they were out of
sight for ABSENT_S, so someone standing in front of the car is greeted once, not every minute.
There is no liveness check: a greeting unlocks nothing.

The greeter has its own FaceEngine because OpenCV's networks must not be shared between threads,
and webcam sign-in may run at the same time.
"""
from __future__ import annotations

import logging
import threading
from collections import deque
from typing import Callable, Deque, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from .matching import match
from .observation import FrameAnalyser

SPOT_EVERY_S = 0.4
VOTE_WINDOW = 5
VOTES_NEEDED = 3
ABSENT_S = 60.0
# Of the frame width. The car camera looks up from the floor, so faces are smaller than at the
# webcam; at VGA this is a 64 px face, which SFace still embeds (the 112 px crop is upscaled). The
# match threshold is unchanged, so small faces cost missed greetings, not wrong ones.
SPOT_MIN_FACE_WIDTH = 0.10
JOIN_S = 5.0

Frames = Callable[[], Optional[Tuple[np.ndarray, int]]]
Enrolled = Mapping[str, Sequence[np.ndarray]]

_log = logging.getLogger(__name__)


class Sightings:
    """The vote and the absence rule, without threads or images."""

    def __init__(self) -> None:
        self._recent: Deque[Optional[str]] = deque(maxlen=VOTE_WINDOW)
        self._last_seen: Dict[str, float] = {}

    def see(self, user_id: Optional[str], now: float) -> Optional[str]:
        """Records one look (the recognised user, or None) and returns the user to greet now, if any."""
        self._recent.append(user_id)
        if user_id is None or self._recent.count(user_id) < VOTES_NEEDED:
            return None
        last = self._last_seen.get(user_id)
        self._last_seen[user_id] = now
        return user_id if last is None or now - last > ABSENT_S else None


class Greeter:
    """The UI thread calls start(), stop() and take(); the looking happens on a worker thread."""

    def __init__(self, engine: FrameAnalyser, clock: Callable[[], float]) -> None:
        self._engine = engine
        self._clock = clock
        self._lock = threading.Lock()
        self._due: List[str] = []
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self, frames: Frames, enrolled: Enrolled) -> None:
        """frames returns the newest frame (BGR) and its counter, or None; enrolled maps user ids to
        their templates and must not change while the greeter runs (restart it instead)."""
        self.stop()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(frames, enrolled, self._stop),
                                        name="faceid-greeter", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.join(JOIN_S)
        with self._lock:
            self._due.clear()

    def take(self) -> List[str]:
        """The users to greet since the last call, oldest first."""
        with self._lock:
            due, self._due = self._due, []
        return due

    def _run(self, frames: Frames, enrolled: Enrolled, stop: threading.Event) -> None:
        try:
            self._watch(frames, enrolled, stop)
        except Exception:  # the worker must end cleanly whatever the engine raises
            _log.exception("car-camera greeter stopped")

    def _watch(self, frames: Frames, enrolled: Enrolled, stop: threading.Event) -> None:
        sightings = Sightings()
        last_frame: Optional[int] = None
        while not stop.wait(SPOT_EVERY_S):
            item = frames()
            if item is None or item[1] == last_frame:
                continue
            frame, last_frame = item
            due = sightings.see(self._recognise(frame, enrolled), self._clock())
            if due is not None:
                with self._lock:
                    self._due.append(due)

    def _recognise(self, frame: np.ndarray, enrolled: Enrolled) -> Optional[str]:
        seen = self._engine.analyse(frame)
        if seen is None or seen.template is None:
            return None
        result = match(seen.template, enrolled)
        return result.user_id if result.accepted else None
