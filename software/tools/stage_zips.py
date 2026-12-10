"""Writes the car zips of a release into dist/: rc_car_stage1.zip, the sketch as rc_car/ holds it (set for stage 1),
and rc_car_stage2.zip, the sketch with the stage 2 parts turned on, with rc_cam/.

Run from anywhere: python3 tools/stage_zips.py
"""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SETTINGS = "rc_car/settings.h"
# rc_car/settings.h holds the left side of each pair exactly once; the stage 2 copy takes the right side.
STAGE2_LINES = (
    ("// Stage 1 (kit parts only): front sonar and wheel speed are not fitted.",
     "// Stage 2: front sonar and wheel speed are fitted."),
    ("constexpr bool HAS_FRONT_SONAR = false;", "constexpr bool HAS_FRONT_SONAR = true; "),
    ("constexpr bool HAS_WHEEL_SPEED = false;", "constexpr bool HAS_WHEEL_SPEED = true; "),
)


def stage2_settings() -> bytes:
    text = (ROOT / SETTINGS).read_bytes().decode("utf-8")
    for stage1, stage2 in STAGE2_LINES:
        if text.count(stage1) != 1:
            raise SystemExit(f"{SETTINGS} is not set for stage 1: expected one line '{stage1}'")
        text = text.replace(stage1, stage2)
    return text.encode("utf-8")


def write_zip(name: str, folders: tuple, replaced: dict) -> None:
    """Zips folders under their own names, taking the bytes in replaced in place of those files."""
    with zipfile.ZipFile(DIST / name, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder in folders:
            for path in sorted(p for p in (ROOT / folder).rglob("*") if p.is_file() and p.name != ".DS_Store"):
                entry = path.relative_to(ROOT).as_posix()
                archive.writestr(zipfile.ZipInfo.from_file(path, entry), replaced.get(entry, path.read_bytes()),
                                 zipfile.ZIP_DEFLATED)
    print(DIST / name)


def main() -> None:
    stage2 = stage2_settings()
    DIST.mkdir(exist_ok=True)
    write_zip("rc_car_stage1.zip", ("rc_car",), {})
    write_zip("rc_car_stage2.zip", ("rc_car", "rc_cam"), {SETTINGS: stage2})


if __name__ == "__main__":
    main()
