"""Downloads the face detector and recogniser (plus their licences) into faceid/models/.

    python tools/fetch_face_models.py [MODELS_DIR]

Every file is pinned to one opencv_zoo commit and a SHA-256; a file that is already present with
the right hash is left alone, and a download with the wrong hash is discarded.
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from faceid.modelfiles import FETCHED_FILES, MODELS_DIR, ModelFile  # noqa: E402

TIMEOUT_S = 60
CHUNK_BYTES = 1 << 20


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(entry: ModelFile, target: Path) -> None:
    partial = target.with_name(target.name + ".part")
    digest = hashlib.sha256()
    try:
        with urllib.request.urlopen(entry.url, timeout=TIMEOUT_S) as response, partial.open("wb") as out:
            for chunk in iter(lambda: response.read(CHUNK_BYTES), b""):
                digest.update(chunk)
                out.write(chunk)
        if digest.hexdigest() != entry.sha256:
            raise RuntimeError(f"{entry.name}: SHA-256 {digest.hexdigest()} does not match the pinned {entry.sha256}")
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)


def fetch(entry: ModelFile, models_dir: Path) -> str:
    target = models_dir / entry.name
    if target.is_file() and sha256_of(target) == entry.sha256:
        return "present"
    download(entry, target)
    return "downloaded"


def main(argv: list) -> int:
    models_dir = Path(argv[1]) if len(argv) > 1 else MODELS_DIR
    models_dir.mkdir(parents=True, exist_ok=True)
    for entry in FETCHED_FILES:
        print(f"{entry.name}: {fetch(entry, models_dir)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
