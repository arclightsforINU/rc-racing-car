"""Builds the simulated car for the demo build: software/rc_car compiled for this computer with the
Arduino stand-ins of software/rc_car_tests and the world of software/rc_car_sim.

    python tools/build_car_sim.py        (from software/WheelMonitor)

Writes carlink/car_sim/rc_car_sim (rc_car_sim.exe on Windows). Needs a C++ compiler: c++ (Xcode
command line tools) on macOS, g++ (MinGW-w64) on Windows. The sketch's own entry file (rc_car.ino)
is the only car source left out: it holds the board-only start-up.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOFTWARE = ROOT.parent
CAR, STANDINS, SIM = SOFTWARE / "rc_car", SOFTWARE / "rc_car_tests", SOFTWARE / "rc_car_sim"
OUT_DIR = ROOT / "carlink" / "car_sim"
EXECUTABLE = "rc_car_sim.exe" if sys.platform == "win32" else "rc_car_sim"

# Windows: link the C++ runtime in, so the demo build carries no MinGW DLLs; winmm for 1 ms sleeps.
PLATFORM_FLAGS = {"win32": ["-static", "-lwinmm"]}


def compiler() -> str:
    for name in ("c++", "g++", "clang++"):
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit("no C++ compiler found (c++, g++ or clang++)")


def build(out_dir: Path) -> int:
    """Compiles into out_dir; returns the compiler's exit code."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = sorted(CAR.glob("*.cpp")) + [SIM / "sim.cpp"]
    command = [compiler(), "-std=c++11", "-O2", "-w", f"-I{STANDINS}", f"-I{CAR}", *map(str, sources),
               "-o", str(out_dir / EXECUTABLE), "-pthread", *PLATFORM_FLAGS.get(sys.platform, [])]
    return subprocess.run(command).returncode


def main() -> int:
    code = build(OUT_DIR)
    if code == 0:
        print(OUT_DIR / EXECUTABLE)
    return code


if __name__ == "__main__":
    sys.exit(main())
