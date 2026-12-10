"""Splits the body of a multipart/x-mixed-replace stream into JPEG images.

The ESP32-CAM sends each frame as a part with Content-Type, Content-Length and X-Timestamp headers.
Content-Length is used when a part carries it. Without it (or with a length that does not end in a
JPEG end marker) the part is cut at the first end-of-image marker, so a firmware that drops
headers, or a stream that was joined in the middle, still yields frames. Bytes that belong to no
part are discarded.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

SOI = b"\xff\xd8"
EOI = b"\xff\xd9"
MAX_FRAME_BYTES = 4 * 1024 * 1024
# Headers and boundary lines of one part are far shorter than this; more bytes without a JPEG
# start mean the stream carries something else.
MAX_HEADER_BYTES = 8192
_LENGTH = re.compile(rb"content-length:\s*(\d+)", re.IGNORECASE)
_SOF_MARKERS = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}


class MjpegParser:
    def __init__(self) -> None:
        self._buffer = bytearray()
        # True once the buffer starts at an image start; _expected is that part's declared length.
        self._aligned = False
        self._expected: Optional[int] = None

    def feed(self, data: bytes) -> List[bytes]:
        """Adds received bytes; returns the JPEG images that are now complete, in order."""
        self._buffer += data
        frames: List[bytes] = []
        while True:
            frame = self._next_frame()
            if frame is None:
                return frames
            if frame:
                frames.append(frame)

    def _next_frame(self) -> Optional[bytes]:
        """The next image, b"" for a part that held none (call again), None when more bytes are needed."""
        buffer = self._buffer
        if not self._aligned and not self._align():
            return None
        if len(buffer) > MAX_FRAME_BYTES:
            self._reset()
            return None
        if self._expected is None:
            end = buffer.find(EOI, 2)
            return None if end < 0 else self._take(end + 2, end + 2)
        if len(buffer) < self._expected:
            return None
        end = buffer.rfind(EOI, 2, self._expected)
        if end < 0:
            return self._take(2, 0)  # not a JPEG after all: skip its start and look for the next one
        return self._take(self._expected, end + 2)

    def _align(self) -> bool:
        """Drops the part headers in front of the next image start, remembering the declared length."""
        buffer = self._buffer
        start = buffer.find(SOI)
        if start < 0:
            del buffer[:max(len(buffer) - MAX_HEADER_BYTES, 0)]
            return False
        self._expected = _declared_length(bytes(buffer[:start]))
        del buffer[:start]
        self._aligned = True
        return True

    def _take(self, consumed: int, size: int) -> bytes:
        frame = bytes(self._buffer[:size])
        del self._buffer[:consumed]
        self._aligned = False
        return frame

    def _reset(self) -> None:
        self._buffer.clear()
        self._aligned = False


def _declared_length(header: bytes) -> Optional[int]:
    """The Content-Length nearest to the image, if it is a plausible JPEG size."""
    found = _LENGTH.findall(header)
    if not found:
        return None
    length = int(found[-1])
    return length if 4 <= length <= MAX_FRAME_BYTES else None


def jpeg_size(jpeg: bytes) -> Optional[Tuple[int, int]]:
    """(width, height) from the first start-of-frame segment, without decoding; None if there is none."""
    position = 2
    while position + 9 <= len(jpeg):
        if jpeg[position] != 0xFF:
            return None
        marker = jpeg[position + 1]
        if marker in _SOF_MARKERS:
            return int.from_bytes(jpeg[position + 7:position + 9], "big"), int.from_bytes(jpeg[position + 5:position + 7], "big")
        if marker == 0xFF:
            position += 1
            continue
        position += 2 + int.from_bytes(jpeg[position + 2:position + 4], "big")
    return None
