"""The stage 2 camera without a toolkit: an ESP32-CAM's MJPEG stream, its controls, photos, a
recording next to the run log, and replay of that recording."""
from .api import CameraError
from .photo import default_photo_dir, save_photo
from .recording import Recorder, frames_path, video_path
from .replay import FrameReader
from .service import CameraLike, CameraService
from .snapshot import CameraSnapshot, WifiStatus
from .wifi import PASSWORD, SSID, WifiJoiner

__all__ = ["CameraError", "CameraLike", "CameraService", "CameraSnapshot", "FrameReader", "PASSWORD", "Recorder",
           "SSID", "WifiJoiner", "WifiStatus", "default_photo_dir", "frames_path", "save_photo", "video_path"]
