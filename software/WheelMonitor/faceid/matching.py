"""Template comparison and template bytes.

A template is an L2-normalised float32 128-d SFace embedding, stored as 512 little-endian bytes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

import numpy as np

TEMPLATE_DIM = 128
TEMPLATE_BYTES = TEMPLATE_DIM * 4

# OpenCV documents 0.363 as the SFace cosine threshold (FaceRecognizerSF tutorial, tuned on LFW).
# On four public-domain portraits, same-person pairs scored 0.70 and 0.89 and different-person
# pairs 0.15 to 0.21, so the documented value leaves room; the margin rule and the frame voting
# in flows.py add safety. Re-measure on the real cameras before tightening.
MATCH_THRESHOLD = 0.363
# Best user must beat the second-best user by this much when several users are enrolled.
MIN_MARGIN = 0.10


@dataclass(frozen=True)
class MatchResult:
    """user_id is the best-scoring user even when the match is not accepted (None only when no
    user has a template). margin is best score minus the second-best user's score, 0.0 standing
    in for a missing second user."""
    user_id: Optional[str]
    score: float
    margin: float
    accepted: bool


def match(template: np.ndarray, enrolled: Mapping[str, Sequence[np.ndarray]]) -> MatchResult:
    """A user's score is the best cosine over their templates."""
    scores = sorted(((max(float(template @ t) for t in templates), user_id)
                     for user_id, templates in enrolled.items() if len(templates) > 0), reverse=True)
    if not scores:
        return MatchResult(None, 0.0, 0.0, False)
    best, user_id = scores[0]
    second = scores[1][0] if len(scores) > 1 else 0.0
    margin = best - second
    accepted = best >= MATCH_THRESHOLD and (len(scores) < 2 or margin >= MIN_MARGIN)
    return MatchResult(user_id, best, margin, accepted)


def normalised(vector: np.ndarray) -> np.ndarray:
    flat = np.asarray(vector, dtype=np.float32).reshape(-1)
    return flat / np.float32(np.linalg.norm(flat))


def template_to_bytes(template: np.ndarray) -> bytes:
    return np.asarray(template, dtype="<f4").tobytes()


def template_from_bytes(data: bytes) -> np.ndarray:
    if len(data) != TEMPLATE_BYTES:
        raise ValueError(f"a face template is {TEMPLATE_BYTES} bytes, got {len(data)}")
    template = np.frombuffer(data, dtype="<f4").astype(np.float32)
    if not np.all(np.isfinite(template)):
        raise ValueError("face template holds a non-finite value")
    return template
