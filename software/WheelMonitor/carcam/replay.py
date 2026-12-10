"""Finds the recorded camera frame for a position of a replayed run (see recording.py for the files)."""
from __future__ import annotations

import bisect
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import cv2

from .mjpeg import jpeg_size
from .recording import FRAMES_COLUMNS, frames_path, video_path
from .snapshot import NO_VIDEO, REPLAY, CameraSnapshot

# A position farther than this from every recorded frame has no picture: the camera was lost or
# not yet running, and an old frame would show something that was not there.
MAX_GAP_S = 2.0
JPEG_QUALITY = 90


class FrameReader:
    """Frames of one run. Positions are seconds from the run's first row, like Sample.t."""

    def __init__(self, capture: "cv2.VideoCapture", times: List[float]) -> None:
        self._capture = capture
        self._times = times
        self._next = 0                  # the index the capture will decode next
        self._cached: Optional[CameraSnapshot] = None
        self._cached_index = -1

    @classmethod
    def open(cls, stem: Path, started: datetime) -> Optional["FrameReader"]:
        """None when the run has no readable video. `started` is the run's first row time."""
        if not video_path(stem).is_file() or not frames_path(stem).is_file():
            return None
        try:
            times = _read_times(frames_path(stem), started)
        except (OSError, ValueError):
            return None
        capture = cv2.VideoCapture(str(video_path(stem)))
        if not times or not capture.isOpened():
            capture.release()
            return None
        return cls(capture, times)

    def at(self, position_s: float) -> CameraSnapshot:
        """REPLAY with the last frame at or before the position, or NO_VIDEO when none is near it."""
        index = max(bisect.bisect_right(self._times, position_s) - 1, 0)
        if abs(self._times[index] - position_s) > MAX_GAP_S:
            return CameraSnapshot(state=NO_VIDEO)
        if index != self._cached_index:
            self._cached, self._cached_index = self._decode(index), index
        return self._cached

    def _decode(self, index: int) -> CameraSnapshot:
        if index != self._next:
            self._capture.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, image = self._capture.read()
        self._next = index + 1
        if not ok:
            return CameraSnapshot(state=NO_VIDEO)
        encoded, jpeg = cv2.imencode(".jpg", image, (cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY))
        if not encoded:
            return CameraSnapshot(state=NO_VIDEO)
        data = jpeg.tobytes()
        width, height = jpeg_size(data) or (None, None)
        return CameraSnapshot(state=REPLAY, jpeg=data, frame=index + 1, width=width, height=height)

    def close(self) -> None:
        self._capture.release()


def _read_times(path: Path, started: datetime) -> List[float]:
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        if tuple(next(reader, ())) != FRAMES_COLUMNS:
            raise ValueError("not a frames file of this program")
        return [(datetime.fromisoformat(row[0]) - started).total_seconds() for row in reader if row]
