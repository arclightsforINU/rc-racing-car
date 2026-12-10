import json
import zipfile

from carlink.report import RUNS_INCLUDED, write_report


def test_the_report_holds_logs_settings_newest_runs_and_never_the_users_file(tmp_path):
    home = tmp_path / "WheelMonitor"
    runs = home / "logs"
    runs.mkdir(parents=True)
    for n in range(RUNS_INCLUDED + 2):
        (runs / f"run_20261207_10000{n}.csv").write_text("t\n")
    (runs / "run_20261207_100009.frames.csv").write_text("t\n")
    (home / "settings.json").write_text("{}")
    (home / "users.json").write_text('{"pin": "secret"}')
    (home / "app.log").write_text("started\n")
    path = write_report(tmp_path / "out", {"health": [{"key": "car"}]}, [home / "app.log", home / "app.log.1"],
                        home / "settings.json", runs, wall=0)
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        snapshot = json.loads(archive.read("snapshot.json"))
    assert names == {"snapshot.json", "logs/app.log", "settings.json",
                     *(f"runs/run_20261207_10000{n}.csv" for n in range(2, RUNS_INCLUDED + 2))}
    assert snapshot["health"] == [{"key": "car"}] and "python" in snapshot["environment"]
    assert not any("users" in name for name in names)
