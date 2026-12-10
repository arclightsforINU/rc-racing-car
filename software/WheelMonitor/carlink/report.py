"""A diagnostic report to send to whoever debugs the car: one zip with the program's log, the
settings, the newest run logs and a JSON snapshot of what the program sees right now.

users.json is never included: it holds PIN hashes and face templates. The snapshot lists the
users by name and role only.
"""
from __future__ import annotations

import json
import platform
import sys
import time
import zipfile
from pathlib import Path
from typing import Iterable, Mapping

from . import paths
from .replay import list_runs

RUNS_INCLUDED = 3


def default_report_dir() -> Path:
    return paths.data_dir() / "reports"


def environment() -> dict:
    return {"python": sys.version.split()[0], "platform": platform.platform(), "machine": platform.machine(),
            "frozen": bool(getattr(sys, "frozen", False))}


def write_report(out_dir: Path, snapshot: Mapping, logs: Iterable[Path], settings_path: Path, run_dir: Path,
                 wall: float = None, circuit_text: str = "") -> Path:
    """Writes report-<time>.zip into out_dir and returns its path. Missing files are skipped.
    circuit_text (the circuit check's results, carlink.circuit_data.describe_results) is added as circuit-check.txt."""
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(time.time() if wall is None else wall))
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"report-{stamp}.zip"
    runs = list_runs(run_dir)[:RUNS_INCLUDED]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("snapshot.json", json.dumps({**snapshot, "environment": environment()},
                                                     indent=2, ensure_ascii=False, default=str))
        if circuit_text:
            archive.writestr("circuit-check.txt", circuit_text + "\n")
        for file, folder in [*((p, "logs") for p in logs), (settings_path, ""), *((p, "runs") for p in runs)]:
            if file.is_file():
                archive.write(file, f"{folder}/{file.name}" if folder else file.name)
    return path
