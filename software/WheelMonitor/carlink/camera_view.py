"""The camera as a plain dict for the UI (backend.camera), built from a Frame. No toolkit.

Keys are lowerCamelCase for QML. Anything not measured is None, shown as a dash.
"""
from __future__ import annotations

from typing import Dict, Optional

from carcam import PASSWORD, SSID
from carcam.snapshot import SHOWN

from .cockpit import Frame
from .settings import Settings

# /status names (see CameraWebServer) behind the controls, by the key the UI reads.
SETTING_NAMES = {"framesize": "framesize", "quality": "quality", "brightness": "brightness",
                 "hmirror": "hmirror", "vflip": "vflip", "ledIntensity": "led_intensity"}


def _flag(value: Optional[int]) -> Optional[bool]:
    return None if value is None else bool(value)


def camera_map(frame: Frame, settings: Settings, serial: int) -> Dict:
    """serial changes whenever the picture changes and never repeats, so it can name the image URL
    (image://camera/live/<serial>); 0 while there is no picture."""
    camera = frame.camera
    values = {key: camera.settings.get(name) for key, name in SETTING_NAMES.items()}
    return {
        "enabled": settings.camera, "host": settings.camera_host,
        "state": camera.state, "error": camera.error, "frame": serial if camera.state in SHOWN else 0,
        "width": camera.width, "height": camera.height,
        "fps": camera.fps, "ageMs": camera.age_ms,
        "recording": camera.recording, "recordError": camera.record_error,
        "controlError": camera.control_error,
        "settings": {**values, "hmirror": _flag(values["hmirror"]), "vflip": _flag(values["vflip"])},
        "ssid": SSID, "password": PASSWORD,
        "wifi": {"state": camera.wifi.state, "detail": camera.wifi.detail},
    }
