"""Writes the spoken face-enrolment guidance, sounds/voice/<language>/<prompt key>.wav, from the UI text
(app/strings) with the macOS speech synthesiser (`say`), levelled like the other cues.

    python generate_voice.py        # macOS only; commit the WAV files

The voices are Apple's (Yuna for Korean, Samantha for English); the macOS licence allows their output in
personal, non-commercial projects. Changing a prompt's text means regenerating its file.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parents[1] / "app")]
import generate_sounds as gen  # noqa: E402
import strings  # noqa: E402
from carlink.sound import VOICE_PROMPTS  # noqa: E402

VOICES = {"ko": "Yuna", "en": "Samantha"}
CUE_LUFS = gen.LEVEL_GROUPS["cue"][0]


def speak(text: str, voice: str) -> np.ndarray:
    with tempfile.TemporaryDirectory() as work:
        out = Path(work) / "speech.wav"
        subprocess.run(["say", "-v", voice, "-o", str(out), f"--data-format=LEI16@{gen.RATE}", text], check=True)
        return gen.read_wav(out)


def main() -> None:
    text = strings.load()
    for language, voice in VOICES.items():
        folder = HERE / "voice" / language
        folder.mkdir(parents=True, exist_ok=True)
        for key in VOICE_PROMPTS:
            signal = gen.at_loudness(speak(text[language][key], voice), CUE_LUFS)
            signal = gen.fit(signal, len(signal) / gen.RATE, 0.01)
            gen.write_wav(folder / f"{key}.wav", signal)
            gen.report(f"{language}/{key}", signal)


if __name__ == "__main__":
    main()
