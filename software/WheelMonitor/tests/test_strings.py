import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import strings  # noqa: E402
from carlink import alerts, faults, health  # noqa: E402
from carlink.ports import KINDS  # noqa: E402


def test_every_strings_module_is_listed_and_both_languages_have_the_same_keys():
    folder = Path(strings.__file__).parent
    on_disk = {p.stem for p in folder.glob("*.py")} - {"__init__"}
    assert on_disk == set(strings.MODULES)
    merged = strings.load()
    assert set(merged["ko"]) == set(merged["en"])


def test_every_row_and_reason_has_text_in_both_languages():
    source = Path(health.__file__).read_text(encoding="utf-8")
    reasons = set(re.findall(r'\b(?:OK|WARN|FAIL|OFF), "(\w+)"', source))
    keys = [key for key, _ in health.CHECKS]
    states = (health.OK, health.WARN, health.FAIL, health.OFF)
    text = strings.load()
    wanted = ({f"health.reason.{r}" for r in reasons} | {f"health.{k}" for k in keys}
              | {f"health.state.{s}" for s in states})
    assert len(reasons) > 25 and wanted <= set(text["ko"]) and wanted <= set(text["en"])


def test_every_alert_and_every_fault_has_text_in_both_languages_and_it_names_the_right_stage():
    text = strings.load()
    wanted = {f"alert.{key}.{part}" for key, _, _ in alerts.ALERTS for part in ("title", "body")}
    wanted |= {f"health.reason.{key}" for key in faults.FAULT_KEYS}
    wanted |= {f"connect.port.absent.{kind}" for kind in KINDS}
    wanted |= {f"health.reason.{reason}" for reason in ("front_not_fitted", "speed_not_fitted", "no_port")}
    for language in ("ko", "en"):
        assert wanted <= set(text[language]), sorted(wanted - set(text[language]))
        for key in (k for k in text[language] if k.endswith(".bluetooth") or ".bluetooth." in k):
            assert "USB" not in text[language][key], key
        for key in (k for k in text[language] if k.endswith(".arduino") or ".arduino." in k):
            assert not re.search(r"Bluetooth|블루투스|pairing|페어링", text[language][key]), key


def test_the_not_fitted_texts_name_the_setting_to_change():
    text = strings.load()
    for language in ("ko", "en"):
        assert "HAS_FRONT_SONAR=0" in text[language]["health.reason.front_not_fitted"]
        assert "HAS_WHEEL_SPEED=0" in text[language]["health.reason.speed_not_fitted"]


def test_the_attempts_left_line_reads_the_same_for_every_count():
    assert strings.load()["en"]["auth.lock.attemptsLeft"] == "Attempts left: %1"


def test_qml_never_compares_a_bridge_value_with_null():
    """A Python None in a bridge map arrives in QML as undefined, so `=== null` is always false."""
    qml = Path(strings.__file__).resolve().parents[1] / "qml"
    pattern = re.compile(r"backend\.[\w.]+\s*[!=]==\s*null|(?:session\.user|menu\.user|[\w.]*\.user)\s*[!=]==\s*null")
    hits = [f"{p.name}:{n}" for p in qml.rglob("*.qml") for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
            if pattern.search(line)]
    assert hits == []
