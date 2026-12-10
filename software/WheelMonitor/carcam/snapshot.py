"""What the rest of the program may know about the camera: one immutable value per look."""
from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping, Optional

# Stream states: OFF not started; CONNECTING no frame yet; LIVE frames arriving; LOST a live stream
# stopped and is being reopened; ERROR it never delivered a frame (the reason is in `error`).
# A replayed run shows REPLAY (a recorded frame) or NO_VIDEO (the run has none at this position).
OFF, CONNECTING, LIVE, LOST, ERROR, REPLAY, NO_VIDEO = (
    "off", "connecting", "live", "lost", "error", "replay", "noVideo")
# The states whose picture is current. A frame kept from before a loss is not shown or saved: it
# would pass for what the camera sees now.
SHOWN = (LIVE, REPLAY)

# Joining the camera's Wi-Fi: IDLE nothing asked, JOINING running, JOINED the tool reported success,
# FAILED it reported an error (in `detail`), UNSUPPORTED this system has no join command.
IDLE, JOINING, JOINED, FAILED, UNSUPPORTED = "idle", "joining", "joined", "failed", "unsupported"


@dataclass(frozen=True)
class WifiStatus:
    state: str = IDLE
    detail: str = ""


@dataclass(frozen=True)
class CameraSnapshot:
    """jpeg is the newest frame as the camera sent it (None before the first); `frame` counts the
    frames received this session. fps, age_ms and the sizes are None until they have been measured.
    settings is the camera's last /status answer (integers by name), empty until it has answered."""
    state: str = OFF
    jpeg: Optional[bytes] = None
    frame: int = 0
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None
    age_ms: Optional[int] = None
    error: str = ""
    settings: Mapping[str, int] = field(default_factory=lambda: MappingProxyType({}))
    control_error: str = ""
    recording: bool = False
    record_error: str = ""
    wifi: WifiStatus = WifiStatus()

    @property
    def lost_for_s(self) -> Optional[float]:
        """Seconds since the last frame of a stream that was live and has stopped; None otherwise."""
        return self.age_ms / 1000 if self.state == LOST and self.age_ms is not None else None
