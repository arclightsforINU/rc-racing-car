import csv
from datetime import datetime

from carlink.car_state import Gear, Status
from carlink.logger import COLUMNS, CsvLogger, default_log_dir
from carlink.protocol import NEUTRAL_CONTROLS
from helpers import make_state

SENT = NEUTRAL_CONTROLS


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_no_file_until_the_first_frame(tmp_path):
    logger = CsvLogger(tmp_path / "logs")
    logger.close()
    assert not (tmp_path / "logs").exists()


def test_one_csv_with_header_and_a_row_per_frame(tmp_path):
    stamps = iter([datetime(2026, 12, 9, 10, 0, 0, 123000), datetime(2026, 12, 9, 10, 0, 0, 173000)])
    logger = CsvLogger(tmp_path / "logs", now=lambda: next(stamps))
    logger.write(make_state(seq=1), SENT)
    logger.write(make_state(seq=2, gear=Gear.R, status=Status.IGNITION | Status.REVERSE_LIGHT,
                            output=-20, rear_cm=45, battery_mv=7400, run_time_s=61), (100, 0, 40000, 4, 0xFFFF))
    logger.close()
    assert logger.path.name == "run_20261209_100000.csv"
    table = rows(logger.path)
    assert tuple(table[0]) == COLUMNS and len(table) == 3
    first, second = (dict(zip(COLUMNS, row)) for row in table[1:])
    assert first["time"] == "2026-12-09T10:00:00.123" and first["front_cm"] == "" and first["battery_mv"] == ""
    assert second["gear"] == "R" and second["status"] == "0x0081"
    assert second["flags"] == "IGNITION|REVERSE_LIGHT"
    assert (second["output"], second["rear_cm"], second["battery_mv"], second["run_time_s"]) == (
        "-20", "45", "7400", "61")
    assert [second[c] for c in ("tx_steering", "tx_brake", "tx_accel", "tx_buttons", "tx_dpad")] == [
        "100", "0", "40000", "4", "65535"]


def test_rows_are_on_disk_without_closing(tmp_path):
    logger = CsvLogger(tmp_path)
    logger.write(make_state(), SENT)
    assert len(rows(logger.path)) == 2
    logger.close()


def test_a_write_failure_is_reported_and_never_raised(tmp_path):
    blocked = tmp_path / "logs"
    blocked.write_text("a file where the folder should be")
    logger = CsvLogger(blocked)
    logger.write(make_state(), SENT)
    assert logger.error
    logger.write(make_state(), SENT)


def test_does_not_overwrite_a_run_that_started_in_the_same_second(tmp_path):
    stamp = datetime(2026, 12, 9, 10, 0, 0)
    first = CsvLogger(tmp_path, now=lambda: stamp)
    first.write(make_state(seq=1), SENT)
    first.close()
    second = CsvLogger(tmp_path, now=lambda: stamp)
    second.write(make_state(seq=2), SENT)
    assert second.error
    assert rows(first.path)[1][1] == "1"


def test_default_folder_is_named_logs():
    assert default_log_dir().name == "logs"
