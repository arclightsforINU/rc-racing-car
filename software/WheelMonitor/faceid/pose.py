"""Head yaw and pitch from the five YuNet landmarks.

Geometric approximation, orthographic camera, generic face proportions (millimetres, adult
averages from anthropometric tables). Axes are taken from the eye line, so head roll cancels out.

Yaw: the nose tip sticks out NOSE_PROJECTION_MM in front of the plane of the eyes and mouth
corners. Turning by yaw moves the nose sideways relative to the mid-point of the eye and mouth
centres by P*sin(yaw) while the eye distance shrinks to D*cos(yaw), so
    tan(yaw) = (nose offset / eye distance) * D / P.
Pitch: the same nose offset, vertically, against the point that lies NEUTRAL_NOSE_RATIO of the way
from the eye line to the mouth line when the face is frontal; the eye-mouth distance L shrinks to
L*cos(pitch), so tan(pitch) = (offset / L) * L_real / P.

A flat photograph has no nose protrusion: its landmarks stay in proportion whatever its angle,
so it reads as yaw and pitch near zero. That is what makes the turn challenge hard to fake with a
print.

Accuracy is a few degrees on average faces; the nose protrusion and the neutral nose ratio vary
by person, which biases the pitch most.
"""
from __future__ import annotations

import math
from typing import Sequence, Tuple

import numpy as np

from .observation import Pose

INTEROCULAR_MM = 63.0
EYE_TO_MOUTH_MM = 66.0
NOSE_PROJECTION_MM = 27.5
# Measured on four frontal portraits: 0.59, 0.60, 0.60, 0.61.
NEUTRAL_NOSE_RATIO = 0.60

YAW_GAIN = INTEROCULAR_MM / NOSE_PROJECTION_MM
PITCH_GAIN = EYE_TO_MOUTH_MM / NOSE_PROJECTION_MM


def estimate_pose(landmarks: Sequence[Tuple[float, float]]) -> Pose:
    """landmarks: right eye, left eye, nose tip, right mouth corner, left mouth corner, in any
    unit that is the same along both axes (pixels, not fractions of a non-square frame)."""
    right_eye, left_eye, nose, right_mouth, left_mouth = (np.asarray(p, dtype=float) for p in landmarks)
    across = left_eye - right_eye
    eye_distance = float(np.hypot(*across))
    if eye_distance == 0.0:
        return Pose(0.0, 0.0)
    across_unit = across / eye_distance
    down_unit = np.array([-across_unit[1], across_unit[0]])

    def local(point: np.ndarray) -> Tuple[float, float]:
        offset = point - right_eye
        return float(offset @ across_unit), float(offset @ down_unit)

    eye_x, eye_y = local((right_eye + left_eye) / 2)
    mouth_x, mouth_y = local((right_mouth + left_mouth) / 2)
    nose_x, nose_y = local(nose)
    eye_mouth = mouth_y - eye_y
    if eye_mouth <= 0.0:
        return Pose(0.0, 0.0)

    yaw = math.atan(YAW_GAIN * (nose_x - (eye_x + mouth_x) / 2) / eye_distance)
    neutral_y = eye_y + NEUTRAL_NOSE_RATIO * eye_mouth
    pitch = math.atan(PITCH_GAIN * (neutral_y - nose_y) / eye_mouth)
    return Pose(math.degrees(yaw), math.degrees(pitch))
