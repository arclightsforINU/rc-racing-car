"""Face detection, alignment, embedding and quality checks on top of OpenCV's YuNet and SFace.

Models load on first use so that available() can say what is missing without importing OpenCV.
The engine keeps no frames and writes nothing.

No contrast equalisation (CLAHE) is applied: on darkened and one-side-lit portraits it lowered
the same-person cosine by 0.01 to 0.04 and raised the different-person cosine by 0.00 to 0.05,
and recovered no face that the raw frame lost.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Optional, Tuple

import numpy as np

from .matching import normalised
from .modelfiles import DETECTOR, MODELS_DIR, RECOGNISER
from .observation import BLURRY, TOO_ANGLED, TOO_BRIGHT, TOO_DARK, TOO_FAR, Observation, Pose
from .pose import estimate_pose

DETECT_WIDTH = 640  # frames are shrunk to this width for detection only; alignment uses the original
SCORE_THRESHOLD = 0.7
NMS_THRESHOLD = 0.3
TOP_K = 5000

MIN_FACE_WIDTH = 0.18  # of the frame width
CROP_SIDE = 112        # the face crop is resized to this before measuring sharpness
# Variance of the Laplacian of the CROP_SIDE crop. Four portraits blurred step by step: SFace kept
# its same-person cosine (0.67 to 0.72) down to a variance of about 9, and fell to 0.41 at 5.
# Sensor noise counts as sharpness, so the brightness limit is what rejects very dark frames.
MIN_SHARPNESS = 10.0
MIN_BRIGHTNESS = 45.0   # mean grey of the face box; SFace still matched at a mean of 19 on clean images
MAX_BRIGHTNESS = 225.0
MAX_ABS_YAW_DEG = 40.0
MAX_ABS_PITCH_DEG = 35.0

_LANDMARK_COUNT = 5


def available(models_dir: Path = MODELS_DIR) -> Tuple[bool, str]:
    if importlib.util.find_spec("cv2") is None:
        return False, "opencv is not installed"
    missing = [entry.name for entry in (DETECTOR, RECOGNISER) if not (models_dir / entry.name).is_file()]
    if missing:
        return False, "missing model files: " + ", ".join(missing) + " (run tools/fetch_face_models.py)"
    return True, ""


class FaceEngine:
    def __init__(self, models_dir: Path = MODELS_DIR, min_face_width: float = MIN_FACE_WIDTH) -> None:
        self._models_dir = Path(models_dir)
        self._min_face_width = min_face_width
        self._detector = None
        self._recogniser = None

    def available(self) -> Tuple[bool, str]:
        return available(self._models_dir)

    def _load(self) -> None:
        import cv2  # deferred: only reached once available() said OpenCV is installed
        self._detector = cv2.FaceDetectorYN.create(
            str(self._models_dir / DETECTOR.name), "", (DETECT_WIDTH, DETECT_WIDTH),
            SCORE_THRESHOLD, NMS_THRESHOLD, TOP_K)
        self._recogniser = cv2.FaceRecognizerSF.create(str(self._models_dir / RECOGNISER.name), "")

    def analyse(self, frame_bgr: np.ndarray) -> Optional[Observation]:
        """The largest face of frame_bgr (HxWx3 uint8), or None when there is no face."""
        if self._detector is None:
            self._load()
        row = self._largest_face(frame_bgr)
        if row is None:
            return None
        height, width = frame_bgr.shape[:2]
        points = row[4:4 + 2 * _LANDMARK_COUNT].reshape(_LANDMARK_COUNT, 2)
        pose = estimate_pose(points)
        issue = quality_issue(frame_bgr, row[:4], pose, self._min_face_width)
        return Observation(
            box=_clipped_box(row[:4], width, height),
            landmarks=tuple((float(x) / width, float(y) / height) for x, y in points),
            pose=pose,
            issue=issue,
            template=None if issue else self._embed(frame_bgr, row))

    def _largest_face(self, frame_bgr: np.ndarray) -> Optional[np.ndarray]:
        import cv2
        height, width = frame_bgr.shape[:2]
        scale = min(1.0, DETECT_WIDTH / width)
        small = frame_bgr if scale == 1.0 else cv2.resize(
            frame_bgr, (round(width * scale), round(height * scale)), interpolation=cv2.INTER_AREA)
        self._detector.setInputSize((small.shape[1], small.shape[0]))
        faces = self._detector.detect(small)[1]
        if faces is None:
            return None
        row = faces[np.argmax(faces[:, 2] * faces[:, 3])].copy()
        row[:14] /= scale
        return row

    def _embed(self, frame_bgr: np.ndarray, row: np.ndarray) -> np.ndarray:
        aligned = self._recogniser.alignCrop(frame_bgr, row)
        return normalised(self._recogniser.feature(aligned))


def _clipped_box(xywh: np.ndarray, width: int, height: int) -> Tuple[float, float, float, float]:
    x0 = min(max(float(xywh[0]), 0.0), width)
    y0 = min(max(float(xywh[1]), 0.0), height)
    x1 = min(max(float(xywh[0] + xywh[2]), 0.0), width)
    y1 = min(max(float(xywh[1] + xywh[3]), 0.0), height)
    return (x0 / width, y0 / height, (x1 - x0) / width, (y1 - y0) / height)


def quality_issue(frame_bgr: np.ndarray, xywh: np.ndarray, pose: Pose,
                  min_face_width: float = MIN_FACE_WIDTH) -> str:
    """The first failed check as a prompt key, "" when the face is usable. The checks run on the
    face box, in the order of what the person can fix first."""
    import cv2
    height, width = frame_bgr.shape[:2]
    x, y, w, h = _clipped_box(xywh, width, height)
    if w < min_face_width:
        return TOO_FAR
    crop = frame_bgr[int(y * height):int(round((y + h) * height)), int(x * width):int(round((x + w) * width))]
    if crop.size == 0:
        return TOO_FAR
    grey = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    brightness = float(grey.mean())
    if brightness < MIN_BRIGHTNESS:
        return TOO_DARK
    if brightness > MAX_BRIGHTNESS:
        return TOO_BRIGHT
    if abs(pose.yaw) > MAX_ABS_YAW_DEG or abs(pose.pitch) > MAX_ABS_PITCH_DEG:
        return TOO_ANGLED
    sized = cv2.resize(grey, (CROP_SIDE, CROP_SIDE), interpolation=cv2.INTER_AREA)
    if cv2.Laplacian(sized, cv2.CV_64F).var() < MIN_SHARPNESS:
        return BLURRY
    return ""
