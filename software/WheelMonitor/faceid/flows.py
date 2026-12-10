"""Enrollment and recognition as state machines fed one camera frame at a time.

feed(frame_bgr, now) returns a frozen view. now is any monotonically increasing clock in seconds;
the flow never reads a clock itself. Once a flow has reached a final stage feed() returns that
final view unchanged. Prompt keys are translation keys for the UI; in a final stage the prompt is
the outcome key.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
from typing import Deque, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import numpy as np

from .matching import MATCH_THRESHOLD, match, normalised, template_to_bytes
from .observation import Box, FrameAnalyser, Observation, Point, Pose, mean_pose

NO_FACE = "face.no_face"
HOLD_STILL = "face.hold_still"
LOOK_STRAIGHT = "face.look_straight"
ENROLLED_PROMPT = "face.enroll.done"
DUPLICATE_PROMPT = "face.enroll.duplicate"
MATCHED_PROMPT = "face.matched"
TIMEOUT = "face.failed.timeout"

ENROLLING = "enrolling"
ENROLLED = "enrolled"
DUPLICATE = "duplicate"
MATCHING = "matching"
MATCHED = "matched"
FAILED = "failed"

ENROLL_TURN_DEG = 10.0       # a pose counts once the head has turned this far its way from straight
ENROLL_CROSS_DEG = 15.0      # and has tilted no further than this up or down
ENROLL_HOLD_FRAMES = 3       # consecutive good frames in the target pose; their templates are averaged
ENROLL_TIMEOUT_S = 90.0

RECOGNITION_WINDOW = 8       # M: the last usable frontal frames that are counted
RECOGNITION_VOTES = 5        # N: of those, this many must agree on one user
MAX_MATCH_YAW_DEG = 20.0
MAX_MATCH_PITCH_DEG = 20.0
RECOGNITION_TIMEOUT_S = 15.0




class PoseTarget(NamedTuple):
    name: str
    yaw: float      # the direction to turn: 1 left, -1 right, 0 neither
    prompt: str


# The first pose is where this person looks straight, taken wherever sign-in would take it; the
# others are a small turn from it (ENROLL_TURN_DEG), the way sign-in's own frames vary. Angles on the
# estimator's own scale carry the camera's place above, below or beside the screen and how far this face
# is from the average one (about +7 degrees yaw and +12 pitch on a laptop camera), which would put a
# target out of reach.
# There is no up or down pose: from five landmarks the estimator reads pitch at a fraction of the real
# tilt. On the Pointing'04 head-pose images (15 people, 2 series) a head 30 degrees down read 6.5 degrees
# down on average and about one series in ten read it as up, while turns read within about 20 % of the truth.
ENROLL_POSES: Tuple[PoseTarget, ...] = (
    PoseTarget("front", 0.0, "face.enroll.look_straight"),
    PoseTarget("left", 1.0, "face.enroll.turn_left"),
    PoseTarget("right", -1.0, "face.enroll.turn_right"),
)



@dataclass(frozen=True)
class FlowView:
    stage: str
    prompt: str
    progress: float                  # 0..1
    box: Optional[Box]               # x, y, w, h as fractions of the frame; None without a face
    landmarks: Tuple[Point, ...]     # five points as fractions of the frame; empty without a face


@dataclass(frozen=True)
class EnrollmentView(FlowView):
    poses_done: Tuple[str, ...]      # names from ENROLL_POSES
    current_pose: str                # "" once the flow is final
    step: str                        # the pose's prompt while enrolling, the outcome once final; unlike
                                     # prompt it does not follow each frame's quality
    templates: Tuple[bytes, ...]     # ENROLL_POSES count of 512-byte templates, only when stage is ENROLLED
    duplicate_of: str                # user id, only when stage is DUPLICATE


@dataclass(frozen=True)
class RecognitionView(FlowView):
    candidate: str                   # user the recent frames agree on, "" if none
    score: float                     # cosine of the latest usable frame against the candidate (or best user)
    user_id: str                     # the recognised user, only when stage is MATCHED


def _face_geometry(obs: Optional[Observation]) -> Tuple[Optional[Box], Tuple[Point, ...]]:
    return (None, ()) if obs is None else (obs.box, obs.landmarks)


def _frame_prompt(obs: Optional[Observation]) -> str:
    """The prompt for a frame that cannot be used: no face, or a failed quality check."""
    if obs is None:
        return NO_FACE
    return obs.issue


class Enrollment:
    """Takes one template per pose in ENROLL_POSES. existing maps user id to enrolled templates;
    a template that already matches one of them ends the flow with stage DUPLICATE."""

    def __init__(self, engine: FrameAnalyser, existing: Mapping[str, Sequence[np.ndarray]],
                 started_at: float) -> None:
        self._engine = engine
        self._existing = existing
        self._started_at = started_at
        self._captured: List[np.ndarray] = []
        self._hold: List[Observation] = []
        self._straight: Optional[Pose] = None
        self._final: Optional[EnrollmentView] = None
        self.view = self._view(ENROLLING, ENROLL_POSES[0].prompt, None)

    @property
    def finished(self) -> bool:
        return self._final is not None

    def feed(self, frame_bgr: np.ndarray, now: float) -> EnrollmentView:
        if self._final is not None:
            return self._final
        if now - self._started_at > ENROLL_TIMEOUT_S:
            return self._finish(FAILED, TIMEOUT, None)
        obs = self._engine.analyse(frame_bgr)
        target = ENROLL_POSES[len(self._captured)]
        if obs is None or obs.issue:
            self._hold.clear()
            return self._publish(ENROLLING, _frame_prompt(obs), obs)
        if not self._reached(obs, target):
            self._hold.clear()
            return self._publish(ENROLLING, target.prompt, obs)
        self._hold.append(obs)
        if len(self._hold) < ENROLL_HOLD_FRAMES:
            return self._publish(ENROLLING, HOLD_STILL, obs)
        return self._capture(obs)

    def _reached(self, obs: Observation, target: PoseTarget) -> bool:
        if self._straight is None:
            return _near_frontal(obs)
        return _turned(obs.pose.relative_to(self._straight), target)

    def _capture(self, obs: Observation) -> EnrollmentView:
        template = normalised(np.mean([held.template for held in self._hold], axis=0))
        pose = mean_pose([held.pose for held in self._hold])
        self._hold.clear()
        known = match(template, self._existing)
        if known.user_id is not None and known.score >= MATCH_THRESHOLD:
            return self._finish(DUPLICATE, DUPLICATE_PROMPT, obs, duplicate_of=known.user_id)
        self._straight = self._straight or pose
        self._captured.append(template)
        if len(self._captured) < len(ENROLL_POSES):
            return self._publish(ENROLLING, ENROLL_POSES[len(self._captured)].prompt, obs)
        return self._finish(ENROLLED, ENROLLED_PROMPT, obs)

    def _publish(self, stage: str, prompt: str, obs: Optional[Observation]) -> EnrollmentView:
        self.view = self._view(stage, prompt, obs)
        return self.view

    def _finish(self, stage: str, prompt: str, obs: Optional[Observation],
                duplicate_of: str = "") -> EnrollmentView:
        templates = tuple(template_to_bytes(t) for t in self._captured) if stage == ENROLLED else ()
        self._final = self._view(stage, prompt, obs, templates=templates, duplicate_of=duplicate_of)
        self.view = self._final
        return self._final

    def _view(self, stage: str, prompt: str, obs: Optional[Observation], templates: Tuple[bytes, ...] = (),
              duplicate_of: str = "") -> EnrollmentView:
        done = len(self._captured)
        final = stage != ENROLLING
        progress = 1.0 if stage == ENROLLED else (done + len(self._hold) / ENROLL_HOLD_FRAMES) / len(ENROLL_POSES)
        box, landmarks = _face_geometry(obs)
        return EnrollmentView(
            stage=stage, prompt=prompt, progress=progress, box=box, landmarks=landmarks,
            poses_done=tuple(p.name for p in ENROLL_POSES[:done]),
            current_pose="" if final else ENROLL_POSES[done].name,
            step=prompt if final else ENROLL_POSES[done].prompt,
            templates=templates, duplicate_of=duplicate_of)


def _turned(pose: Pose, target: PoseTarget) -> bool:
    return pose.yaw * target.yaw >= ENROLL_TURN_DEG and abs(pose.pitch) <= ENROLL_CROSS_DEG


def _near_frontal(obs: Observation) -> bool:
    return abs(obs.pose.yaw) <= MAX_MATCH_YAW_DEG and abs(obs.pose.pitch) <= MAX_MATCH_PITCH_DEG


class Recognition:
    """Matches a straight-on face against enrolled (user id -> templates) by frame voting: MATCHED once
    RECOGNITION_VOTES of the last RECOGNITION_WINDOW usable frames agree on one user. There is no
    liveness check (the user chose a quick sign-in), so a good photo of an enrolled user could pass;
    a face that matches no one, or two users alike, never does."""

    def __init__(self, engine: FrameAnalyser, enrolled: Mapping[str, Sequence[np.ndarray]],
                 started_at: float) -> None:
        self._engine = engine
        self._enrolled = enrolled
        self._started_at = started_at
        self._votes: Deque[Optional[str]] = deque(maxlen=RECOGNITION_WINDOW)
        self._candidate = ""
        self._score = 0.0
        self._final: Optional[RecognitionView] = None
        self.view = self._view(MATCHING, NO_FACE, None)

    @property
    def finished(self) -> bool:
        return self._final is not None

    def feed(self, frame_bgr: np.ndarray, now: float) -> RecognitionView:
        if self._final is not None:
            return self._final
        obs = self._engine.analyse(frame_bgr)
        if now - self._started_at > RECOGNITION_TIMEOUT_S:
            return self._finish(FAILED, TIMEOUT, obs)
        if obs is None or obs.issue:
            return self._publish(MATCHING, _frame_prompt(obs), obs)
        if not _near_frontal(obs):
            return self._publish(MATCHING, LOOK_STRAIGHT, obs)
        result = match(obs.template, self._enrolled)
        self._score = result.score
        self._votes.append(result.user_id if result.accepted else None)
        user, count = self._leader()
        if count < RECOGNITION_VOTES:
            return self._publish(MATCHING, HOLD_STILL, obs, candidate=user)
        self._candidate = user
        return self._finish(MATCHED, MATCHED_PROMPT, obs, user_id=user)

    def _leader(self) -> Tuple[str, int]:
        counts = Counter(user for user in self._votes if user is not None)
        if not counts:
            return "", 0
        return counts.most_common(1)[0]

    def _publish(self, stage: str, prompt: str, obs: Optional[Observation], candidate: str = "") -> RecognitionView:
        self.view = self._view(stage, prompt, obs, candidate=candidate or self._candidate)
        return self.view

    def _finish(self, stage: str, prompt: str, obs: Optional[Observation], user_id: str = "") -> RecognitionView:
        self._final = self._view(stage, prompt, obs, candidate=self._candidate, user_id=user_id)
        self.view = self._final
        return self._final

    def _view(self, stage: str, prompt: str, obs: Optional[Observation], candidate: str = "",
              user_id: str = "") -> RecognitionView:
        box, landmarks = _face_geometry(obs)
        return RecognitionView(
            stage=stage, prompt=prompt, progress=self._progress(stage), box=box, landmarks=landmarks,
            candidate=candidate, score=self._score, user_id=user_id)

    def _progress(self, stage: str) -> float:
        if stage == MATCHED:
            return 1.0
        if stage == FAILED:
            return self.view.progress
        return min(self._leader()[1] / RECOGNITION_VOTES, 1.0)
