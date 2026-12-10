"""Webcam face sign-in with no UI toolkit: Python, OpenCV (YuNet + SFace) and numpy only.

Greeter watches the car camera (stage 2) for enrolled people to greet. FaceService runs the camera and one flow (Enrollment or Recognition) on a worker thread and gives
the UI a Snapshot to draw. FaceEngine turns a frame into an Observation; flows.py holds the state
machines and matching.py the template comparison. Only templates leave this package: camera
frames are never written anywhere, and the package writes no file at all.
"""
from __future__ import annotations

from .camera import Camera
from .engine import FaceEngine
from .flows import (DUPLICATE, ENROLL_POSES, ENROLLED, ENROLLING, FAILED, MATCHED, MATCHING,
                    Enrollment, EnrollmentView, FlowView, Recognition, RecognitionView)
from .greeter import SPOT_MIN_FACE_WIDTH, Greeter
from .matching import (MATCH_THRESHOLD, MIN_MARGIN, TEMPLATE_BYTES, MatchResult, match,
                       template_from_bytes, template_to_bytes)
from .observation import Observation, Pose
from .service import FaceService, Snapshot

__all__ = [
    "Camera", "DUPLICATE", "ENROLLED", "ENROLLING", "ENROLL_POSES", "Enrollment", "EnrollmentView",
    "FAILED", "FaceEngine", "FaceService", "FlowView", "Greeter", "SPOT_MIN_FACE_WIDTH", "MATCHED", "MATCHING",
    "MATCH_THRESHOLD", "MIN_MARGIN", "MatchResult", "Observation", "Pose", "Recognition",
    "RecognitionView", "Snapshot", "TEMPLATE_BYTES", "match", "template_from_bytes",
    "template_to_bytes",
]
