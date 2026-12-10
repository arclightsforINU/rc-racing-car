"""UI text in Korean and English. One module per area (MODULES), each with KO and EN dicts of the
same keys; load() merges them and refuses a duplicate or missing key, so a screen can never show a
key instead of a word. The list is explicit because a frozen build cannot discover modules."""
from __future__ import annotations

import importlib
from typing import Dict

LANGUAGES = ("ko", "en")
MODULES = ("common", "alerts", "auth", "drive", "car", "wheel", "connect", "diagnostics", "health", "camera", "logs",
           "settings", "circuit", "demo")


def load() -> Dict[str, Dict[str, str]]:
    merged: Dict[str, Dict[str, str]] = {"ko": {}, "en": {}}
    for name in MODULES:
        module = importlib.import_module(f"{__name__}.{name}")
        ko, en = module.KO, module.EN
        if set(ko) != set(en):
            raise ValueError(f"{name}: keys differ: {sorted(set(ko) ^ set(en))}")
        clash = set(ko) & set(merged["ko"])
        if clash:
            raise ValueError(f"{name}: keys defined twice: {sorted(clash)}")
        merged["ko"].update(ko)
        merged["en"].update(en)
    return merged
