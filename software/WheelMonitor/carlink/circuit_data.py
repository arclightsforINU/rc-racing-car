"""The design page's "1단계 점검" cards for the laptop: for each function, what it does, its wiring path with
wire numbers, what to check when it does not work (Korean and English) and the drawings dimmed to its
circuit. Everything in circuit_data/ is written by design/scripts/export_circuits.py from design/src/check.js
and must not be edited by hand; stale_sources() says when the export no longer matches its sources.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence

DATA_DIR = Path(__file__).resolve().parent / "circuit_data"
DESIGN_DIR = Path(__file__).resolve().parents[3] / "design"
MANIFEST = "circuits.json"
DRAWINGS = ("pins", "shield", "rails")   # the order the screen offers them


def source_digest(path: Path) -> str:
    """Matches the exporter: line endings are normalised so a CRLF checkout gives the same digest."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def plain(markup: str) -> str:
    """The text of an exported string without its RichText markup, for logs and reports."""
    text = html.unescape(re.sub(r"<[^>]+>", "", markup)).replace(" ", " ")
    return re.sub(r" {2,}", " ", text).strip()


class Catalog:
    def __init__(self, folder: Path = DATA_DIR) -> None:
        self.folder = folder
        document = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
        self.sources: Dict[str, str] = document["sources"]
        self._circuits: Mapping[str, dict] = document["circuits"]

    @property
    def ids(self) -> Sequence[str]:
        return tuple(self._circuits)

    def stale_sources(self, design_dir: Path = DESIGN_DIR) -> List[str]:
        """The sources the export was made from that are missing or changed since (relative names)."""
        return [name for name, digest in self.sources.items()
                if not (design_dir / name).is_file() or source_digest(design_dir / name) != digest]

    def info(self, circuit_id: str, language: str, night: bool) -> Optional[dict]:
        """The card for QML: texts as RichText, a colour, and the drawings as [{key, url}] for the
        scheme in use. None for an id the design page does not have."""
        circuit = self._circuits.get(circuit_id)
        if circuit is None:
            return None
        scheme = "dark" if night else "light"
        images = circuit["images"]
        files = {"pins": images["pins"][scheme], "shield": images["shield"], "rails": images["rails"][scheme]}
        return {**circuit[language], "id": circuit_id, "color": circuit["color"],
                "drawings": [{"key": key, "url": (self.folder / files[key]).as_uri()} for key in DRAWINGS]}


def describe_results(rows: Sequence[Mapping], txt: Mapping[str, str], catalog: Catalog, language: str) -> str:
    """One line per step and, for each that failed, what to fix, the card's wiring path and checks, and the shared lines.
    rows are the "results" of CircuitCheck.view(); txt is a strings dict in the language to write."""
    lines: List[str] = []
    for row in rows:
        name, outcome = txt[f"circuit.step.{row['step']}"], txt[f"circuit.outcome.{row['outcome']}"]
        lines.append(f"{name}: {outcome}" + (f" ({row['detail']})" if row["detail"] else ""))
        if row["reason"]:
            lines.append(f"  {txt['circuit.fix.' + row['reason']]}")
        card = catalog.info(row["circuit"], language, False) if row["outcome"] == "fail" else None
        if card is None:
            continue
        lines.append(f"  [{plain(card['title'])} {plain(card['pin'])}] {plain(card['pathTitle'])}:")
        lines += [f"    {n}. {plain(item)}" for n, item in enumerate(card["path"], 1)]
        lines.append(f"  {plain(card['checkTitle'])}:")
        lines += [f"    - {plain(item)}" for item in card["check"]]
        shared = [catalog.info(also, language, False) for also in row["also"]]
        if shared:
            lines.append(f"  {txt['circuit.fail.also']}: " + ", ".join(plain(c["title"]) for c in shared))
    return "\n".join(lines)
