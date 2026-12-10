import json

import pytest

from carlink import settings
from carlink.settings import Settings


def test_missing_file_gives_defaults_without_a_problem(tmp_path):
    assert settings.load(tmp_path / "settings.json") == (Settings(), [])


def test_round_trip(tmp_path):
    path = tmp_path / "sub" / "settings.json"
    chosen = Settings(language="en", theme="headlights", volume=30, port="COM5")
    assert settings.save(chosen, path) == ""
    assert settings.load(path) == (chosen, [])


def test_bad_values_fall_back_one_by_one_and_are_reported(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"language": "fr", "volume": 55, "interval_ms": True, "unknown": 1}))
    loaded, problems = settings.load(path)
    assert loaded == Settings(volume=55)
    assert problems == ["language='fr'", "interval_ms=True"]


def test_a_stored_baud_rate_is_dropped_the_next_time_the_file_is_written(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"volume": 55, "baud": 9600}))
    loaded, problems = settings.load(path)
    assert problems == [] and not hasattr(loaded, "baud")
    assert settings.save(loaded, path) == ""
    assert "baud" not in json.loads(path.read_text())


def test_unreadable_file_is_left_alone(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{not json")
    loaded, problems = settings.load(path)
    assert loaded == Settings() and len(problems) == 1
    assert path.read_text() == "{not json"


def test_changed_validates():
    assert settings.changed(Settings(), "interval_ms", 30).interval_ms == 30
    with pytest.raises(ValueError):
        settings.changed(Settings(), "interval_ms", 1)
    with pytest.raises(ValueError):
        settings.changed(Settings(), "nope", 1)


def test_drive_sound_defaults_to_the_engine_and_takes_only_the_listed_choices(tmp_path):
    assert Settings().drive_sound == "electric"
    assert settings.changed(Settings(), "drive_sound", "electric").drive_sound == "electric"
    assert settings.changed(Settings(), "drive_sound", "off").drive_sound == "off"
    with pytest.raises(ValueError):
        settings.changed(Settings(), "drive_sound", "diesel")
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"drive_sound": "turbine", "volume": 55}))
    loaded, problems = settings.load(path)
    assert loaded == Settings(volume=55) and problems == ["drive_sound='turbine'"]
