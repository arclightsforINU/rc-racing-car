"""The bridge's camera section: backend.camera, its slots and the "camera" image provider."""
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtGui")

from PySide6.QtGui import QGuiApplication  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import strings  # noqa: E402
from bridge import Bridge, CameraImageProvider  # noqa: E402
from camera_helpers import FakeCamera, encode_jpeg, live_snapshot, numbered_jpeg, road_scene  # noqa: E402
from carlink.cockpit import Cockpit  # noqa: E402
from carlink.sound import NullAudio  # noqa: E402
from test_bridge_face import NoWheel  # noqa: E402
from wheel import WheelInput  # noqa: E402


@pytest.fixture(scope="module")
def app():
    yield QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture
def made(app, tmp_path):
    camera = FakeCamera()
    cockpit = Cockpit(WheelInput(NoWheel()), NullAudio(), "", tmp_path / "settings.json", tmp_path / "logs",
                      users_path=tmp_path / "users.json", camera_factory=lambda: camera, photo_dir=tmp_path / "photos")
    bridge = Bridge(cockpit, strings.load(), list_ports=lambda: [])
    yield cockpit, bridge, camera
    bridge.close()


def test_the_camera_map_is_published_with_the_settings_it_follows(made):
    cockpit, bridge, camera = made
    assert bridge.camera["state"] == "off" and bridge.camera["enabled"] is False and bridge.camera["frame"] == 0
    bridge.setSetting("camera", True)
    camera.shot = live_snapshot(numbered_jpeg(5))
    bridge.tick()
    assert bridge.camera["enabled"] is True and bridge.camera["state"] == "live" and bridge.camera["frame"] > 0
    assert (bridge.camera["ssid"], bridge.camera["password"]) == ("RC-CAM", "rccar1234")


def test_the_picture_number_changes_with_each_new_frame_and_not_otherwise(made):
    cockpit, bridge, camera = made
    camera.shot = live_snapshot(numbered_jpeg(5))
    bridge.tick()
    first = bridge.camera["frame"]
    bridge.tick()
    assert bridge.camera["frame"] == first
    camera.shot = live_snapshot(numbered_jpeg(6))
    bridge.tick()
    assert bridge.camera["frame"] != first


def test_slots_reach_the_camera(made):
    cockpit, bridge, camera = made
    bridge.setCameraControl("framesize", 11.0)           # QML numbers arrive as floats
    bridge.joinCameraWifi()
    assert camera.controls == [("framesize", 11)] and isinstance(camera.controls[0][1], int) and camera.joins == 1


def test_take_photo_returns_the_file_or_the_reason(made, tmp_path):
    cockpit, bridge, camera = made
    result = bridge.takePhoto()
    assert result["ok"] is False and result["error"]
    camera.shot = live_snapshot(numbered_jpeg(5))
    bridge.tick()
    result = bridge.takePhoto()
    assert result["ok"] and Path(result["path"]).parent == tmp_path / "photos" and Path(result["path"]).name == result["name"]


def test_the_image_provider_serves_the_frame_being_shown(made):
    cockpit, bridge, camera = made
    provider = CameraImageProvider(bridge)
    assert provider.requestImage("live/0", None, None).isNull()
    camera.shot = live_snapshot(encode_jpeg(road_scene(320, 240)))
    bridge.tick()
    image = provider.requestImage(f"live/{bridge.camera['frame']}", None, None)
    assert (image.width(), image.height()) == (320, 240)
