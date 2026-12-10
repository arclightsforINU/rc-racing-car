"""The Drive screen's distance zones (Zones.qml) and the rear beep stages (carlink.sound) are one rule
written in two languages; this fails when they drift, as test_car_rules.py does for the car sketch."""
import re
from pathlib import Path

from carlink import sound
from carlink.sound import rear_stage

ZONES_QML = Path(__file__).resolve().parents[1] / "app" / "qml" / "components" / "Zones.qml"


def zone_value(name):
    match = re.search(rf"\breadonly property real {name}:\s*(\d+)\s*$", ZONES_QML.read_text(encoding="utf-8"), re.M)
    assert match, f"{name} not found in Zones.qml"
    return int(match.group(1))


def test_rear_stage_limits_match_the_zones_the_drive_screen_draws():
    assert (sound.REAR_NEAR_CM, sound.REAR_FAR_CM, sound.REAR_RANGE_CM) == (
        zone_value("nearCm"), zone_value("farCm"), zone_value("rangeCm"))


def test_each_stage_covers_one_zone_colour():
    """Red zone = continuous tone, amber = fast beeps, green inside the range = slow beeps."""
    near, far, reach = zone_value("nearCm"), zone_value("farCm"), zone_value("rangeCm")
    expected = {"rear_tone": range(0, near + 1), "rear_beep_fast": range(near + 1, far + 1),
                "rear_beep_slow": range(far + 1, reach + 1)}
    for name, distances in expected.items():
        assert {rear_stage(cm).sound for cm in distances} == {name}
    assert rear_stage(reach + 1) is None
