"""The camera recorded next to a run log: <stem>.avi (Motion JPEG) and <stem>.frames.csv.

frames.csv has one row per video frame, in order, with the time the frame arrived written like the
run log's time column (local ISO time, milliseconds), so a replay can find the frame for any
position of the run. The video keeps the size of its first frame; later frames are scaled to it.
The AVI's own frame rate is only nominal: the real timing is in frames.csv.
"""
from __future__ import annotations

import csv
import queue
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np

NOMINAL_FPS = 15.0
QUEUE_FRAMES = 64          # about 4 s of video; frames beyond it are dropped, not waited for
JOIN_S = 10.0
FRAMES_COLUMNS = ("time",)


def video_path(stem: Path) -> Path:
    return stem.with_name(stem.name + ".avi")


def frames_path(stem: Path) -> Path:
    return stem.with_name(stem.name + ".frames.csv")


def format_time(when: datetime) -> str:
    return when.isoformat(timespec="milliseconds")


class _Output:
    """The two files of one recording; the video size is that of the first image."""

    def __init__(self, stem: Path, first: np.ndarray, fps: float) -> None:
        self._size = (first.shape[1], first.shape[0])
        stem.parent.mkdir(parents=True, exist_ok=True)
        self._file = frames_path(stem).open("x", newline="", encoding="utf-8")
        self._video = cv2.VideoWriter(str(video_path(stem)), cv2.VideoWriter_fourcc(*"MJPG"), fps, self._size)
        if not self._video.isOpened():
            self._file.close()
            raise OSError("the video file could not be created")
        self._rows = csv.writer(self._file)
        self._rows.writerow(FRAMES_COLUMNS)

    def write(self, image: np.ndarray, when: datetime) -> None:
        if (image.shape[1], image.shape[0]) != self._size:
            image = cv2.resize(image, self._size)
        self._video.write(image)
        self._rows.writerow((format_time(when),))
        self._file.flush()

    def close(self) -> None:
        self._video.release()
        self._file.close()


class Recorder:
    """Encodes on its own thread so the stream reader is never held up. add() never blocks or raises;
    a failure stops the recording and is reported through `error`."""

    def __init__(self, stem: Path, fps: float = NOMINAL_FPS) -> None:
        self.stem = stem
        self.error = ""
        self._fps = fps
        self._queue: "queue.Queue[Optional[Tuple[bytes, datetime]]]" = queue.Queue(QUEUE_FRAMES)
        self._thread = threading.Thread(target=self._run, name="camera-recorder", daemon=True)
        self._thread.start()

    def add(self, jpeg: bytes, when: datetime) -> None:
        try:
            self._queue.put_nowait((jpeg, when))
        except queue.Full:
            pass

    def close(self) -> None:
        """Finishes the files; the video is unreadable until this has run."""
        self._queue.put(None)
        self._thread.join(JOIN_S)

    def _run(self) -> None:
        output: Optional[_Output] = None
        while (item := self._queue.get()) is not None:
            if self.error:
                continue  # keep draining so add() and close() never wait on a dead recorder
            try:
                image = cv2.imdecode(np.frombuffer(item[0], np.uint8), cv2.IMREAD_COLOR)
                if image is None:
                    continue
                output = output or _Output(self.stem, image, self._fps)
                output.write(image, item[1])
            except Exception as error:  # OSError from the disk, cv2.error from the codec
                self.error = str(error) or type(error).__name__
                if output is not None:
                    output.close()
                    output = None
        if output is not None:
            output.close()
