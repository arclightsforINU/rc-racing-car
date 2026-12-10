"""What one analysed frame looks like to the sign-in flows."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol, Sequence, Tuple

import numpy as np

Box = Tuple[float, float, float, float]  # x, y, width, height as fractions of the frame
Point = Tuple[float, float]              # x, y as fractions of the frame

# Quality verdicts; the value is also the prompt key the UI translates.
TOO_FAR = "face.too_far"
TOO_DARK = "face.too_dark"
TOO_BRIGHT = "face.too_bright"
BLURRY = "face.blurry"
TOO_ANGLED = "face.too_angled"


@dataclass(frozen=True)
class Pose:
    """Degrees. Positive yaw: the person turns to their own left (the nose moves to the right of
    the camera image). Positive pitch: the person looks up."""
    yaw: float
    pitch: float

    def relative_to(self, straight: Pose) -> Pose:
        return Pose(self.yaw - straight.yaw, self.pitch - straight.pitch)


def mean_pose(poses: Sequence[Pose]) -> Pose:
    return Pose(sum(p.yaw for p in poses) / len(poses), sum(p.pitch for p in poses) / len(poses))


@dataclass(frozen=True)
class Observation:
    """The largest face of one frame. issue is "" when the face is usable; template is then the
    L2-normalised float32 128-d embedding and is None otherwise."""
    box: Box
    landmarks: Tuple[Point, ...]  # right eye, left eye, nose tip, right mouth corner, left mouth corner
    pose: Pose
    issue: str
    template: Optional[np.ndarray]


class FrameAnalyser(Protocol):
    def analyse(self, frame_bgr: np.ndarray) -> Optional[Observation]: ...
