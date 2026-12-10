import shutil
from pathlib import Path

import pytest

from carlink import circuit
from carlink.circuit_data import DESIGN_DIR, Catalog, describe_results, plain

catalog = Catalog()


def test_the_bundled_export_is_not_stale_relative_to_the_design_page():
    if not (DESIGN_DIR / "src" / "check.js").is_file():
        pytest.skip(f"{DESIGN_DIR} is not next to the laptop program, so the export cannot be compared")
    assert "src/check.js" in catalog.sources
    assert catalog.stale_sources() == [], "run design/scripts/build.sh to export the circuits again"


def test_a_changed_or_missing_source_makes_the_export_stale(tmp_path):
    for name in catalog.sources:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if (DESIGN_DIR / name).is_file():
            shutil.copy(DESIGN_DIR / name, target)
        else:
            pytest.skip("design sources are not available")
    assert catalog.stale_sources(tmp_path) == []
    check = tmp_path / "src" / "check.js"
    check.write_text(check.read_text(encoding="utf-8") + "\n// edited\n", encoding="utf-8")
    assert catalog.stale_sources(tmp_path) == ["src/check.js"]
    (tmp_path / "scripts" / "rail.py").unlink()
    assert catalog.stale_sources(tmp_path) == ["src/check.js", "scripts/rail.py"]


def test_line_endings_do_not_change_the_digest(tmp_path):
    if not (DESIGN_DIR / "src" / "check.js").is_file():
        pytest.skip("design sources are not available")
    for name in catalog.sources:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        data = (DESIGN_DIR / name).read_bytes().replace(b"\r\n", b"\n")
        (tmp_path / name).write_bytes(data.replace(b"\n", b"\r\n"))
    assert catalog.stale_sources(tmp_path) == []


def wanted_circuits():
    return {s.circuit for s in circuit.STEPS if s.circuit} | {c for s in circuit.STEPS for c in s.also}


@pytest.mark.parametrize("language", ["ko", "en"])
def test_every_circuit_a_step_points_at_has_all_its_texts_and_drawings(language):
    assert wanted_circuits() <= set(catalog.ids)
    for circuit_id in catalog.ids:
        for night in (True, False):
            card = catalog.info(circuit_id, language, night)
            assert card["title"] and card["job"] and card["path"] and card["check"]
            assert [d["key"] for d in card["drawings"]] == ["pins", "shield", "rails"]
            assert all(Path(d["url"].removeprefix("file://")).name for d in card["drawings"])
    assert catalog.info("nonsense", language, True) is None


def test_every_drawing_file_exists_and_the_scheme_picks_the_file():
    for circuit_id in catalog.ids:
        dark, light = (catalog.info(circuit_id, "en", night) for night in (True, False))
        assert "-dark" in dark["drawings"][0]["url"] and "-light" in light["drawings"][0]["url"]
        for card in (dark, light):
            for drawing in card["drawings"]:
                assert (catalog.folder / drawing["url"].rsplit("/", 1)[1]).is_file()


def test_both_languages_have_the_same_number_of_steps_in_every_list():
    for circuit_id in catalog.ids:
        ko, en = (catalog.info(circuit_id, lang, True) for lang in ("ko", "en"))
        assert len(ko["path"]) == len(en["path"]) and len(ko["check"]) == len(en["check"])
        assert any("가" <= ch <= "힣" for ch in ko["job"]) and en["job"].isascii()


def test_the_report_text_names_the_failed_part_and_what_to_check():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    import strings
    en = strings.load()["en"]
    rows = [
        {"step": "lcd", "outcome": "pass", "reason": "", "detail": "", "circuit": "lcd", "also": []},
        {"step": "headlight", "outcome": "fail", "reason": "headlight.no", "detail": "", "circuit": "head", "also": ["gnd"]},
        {"step": "pot", "outcome": "refused", "reason": "no_ack", "detail": "", "circuit": "pot", "also": []},
    ]
    text = describe_results(rows, en, catalog, "en")
    assert "LCD: Passed" in text and "Headlights: Failed" in text and "Pin" not in text.split("Headlights")[0]
    assert "UNO D5 -> 1 yellow wire -> a1" in text and "Potentiometer: Not tested" in text
    assert text.count("Connection:") == 1   # only the failed part gets its card
    assert "<" not in text and "&nbsp;" not in text


def test_plain_drops_the_markup():
    assert plain('a <span style="background-color:#fff">&nbsp;14&nbsp;</span>b -&gt; c') == "a 14 b -> c"


def test_the_report_zip_carries_the_circuit_check_text(tmp_path):
    import zipfile
    from carlink.report import write_report
    path = write_report(tmp_path, {}, [], tmp_path / "none.json", tmp_path / "runs", circuit_text="LCD: Passed")
    with zipfile.ZipFile(path) as archive:
        assert archive.read("circuit-check.txt").decode() == "LCD: Passed\n"
    plain_report = write_report(tmp_path, {}, [], tmp_path / "none.json", tmp_path / "runs", wall=1.0)
    with zipfile.ZipFile(plain_report) as archive:
        assert "circuit-check.txt" not in archive.namelist()
