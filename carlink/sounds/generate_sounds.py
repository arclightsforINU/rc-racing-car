"""Writes every sound of carlink/sound.py as a 16-bit mono WAV file (numpy only, no downloads).

    python generate_sounds.py [output_dir]      # default: the folder of this script

Loops use whole numbers of cycles per second over a one-second length, and the engine noise is
built in the frequency domain, so every loop is seamless. Changing a recipe here means
regenerating and committing the WAV files.
"""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

RATE = 44100
SEED = 20261209


def time_axis(seconds: float) -> np.ndarray:
    return np.arange(int(round(seconds * RATE))) / RATE


def normalize(signal: np.ndarray, peak: float) -> np.ndarray:
    return signal * (peak / np.max(np.abs(signal)))


def ramp(signal: np.ndarray, seconds: float) -> np.ndarray:
    """Raised-cosine fade in and out, to avoid clicks on one-shot tones."""
    count = int(seconds * RATE)
    window = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, count))
    out = signal.copy()
    out[:count] *= window
    out[-count:] *= window[::-1]
    return out


def periodic_noise(rng: np.random.RandomState, seconds: int, low_hz: int, high_hz: int) -> np.ndarray:
    """Noise limited to low_hz..high_hz that repeats exactly every `seconds`."""
    length = seconds * RATE
    spectrum = np.zeros(length // 2 + 1, dtype=complex)
    bins = np.arange(low_hz * seconds, high_hz * seconds)
    spectrum[bins] = np.exp(2j * np.pi * rng.random_sample(len(bins)))
    return np.fft.irfft(spectrum, n=length)


def engine_layer(rng: np.random.RandomState, base_hz: int, harmonics: int, noise_band: tuple) -> np.ndarray:
    t = time_axis(1.0)
    buzz = sum(np.sin(2 * np.pi * base_hz * k * t + rng.uniform(0, 2 * np.pi)) / k
               for k in range(1, harmonics + 1))
    firing = 1.0 + 0.3 * np.sin(2 * np.pi * (base_hz // 5) * t)
    noise = periodic_noise(rng, 1, *noise_band)
    return normalize(buzz * firing + 0.5 * normalize(noise, np.max(np.abs(buzz))), 0.5)


def ignition() -> np.ndarray:
    t = time_axis(1.3)
    crank = np.where(t < 0.8, np.sin(2 * np.pi * (60 + 40 * t) * t), 0.0)
    crank = crank * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * t))) * (t < 0.8)
    catch_t = np.clip(t - 0.8, 0, None)
    catch = np.sin(2 * np.pi * 70 * t) * np.exp(-catch_t / 0.15) * (t >= 0.8)
    return ramp(normalize(crank * 0.8 + catch, 0.6), 0.01)


def shift() -> np.ndarray:
    t = time_axis(0.15)
    thunk = np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.04)
    click = np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.004)
    return ramp(normalize(thunk + 0.4 * click, 0.6), 0.002)


def horn() -> np.ndarray:
    t = time_axis(1.0)
    tones = sum(np.sin(2 * np.pi * hz * k * t) / k for hz in (392, 494) for k in (1, 3, 5))
    return normalize(tones, 0.5)


def turn_tick() -> np.ndarray:
    t = time_axis(0.03)
    return ramp(normalize(np.sin(2 * np.pi * 2200 * t) * np.exp(-t / 0.006), 0.5), 0.001)


def beep(hz: int) -> np.ndarray:
    t = time_axis(0.07)
    return ramp(0.5 * np.sin(2 * np.pi * hz * t), 0.005)


def tone_loop(hz: int) -> np.ndarray:
    return 0.5 * np.sin(2 * np.pi * hz * time_axis(1.0))


def alert() -> np.ndarray:
    t = time_axis(0.2)
    first = ramp(0.5 * np.sin(2 * np.pi * 880 * t), 0.01)
    second = ramp(0.5 * np.sin(2 * np.pi * 1175 * t), 0.01)
    return np.concatenate([first, np.zeros(int(0.05 * RATE)), second])


def recipes() -> dict:
    rng = np.random.RandomState(SEED)
    return {
        "engine_low": engine_layer(rng, 45, 12, (30, 300)),
        "engine_mid": engine_layer(rng, 90, 14, (60, 800)),
        "engine_high": engine_layer(rng, 180, 16, (120, 2000)),
        "ignition": ignition(),
        "shift": shift(),
        "horn": horn(),
        "turn_tick": turn_tick(),
        "rear_beep_1": beep(800),
        "rear_beep_2": beep(1000),
        "rear_beep_3": beep(1250),
        "rear_beep_4": beep(1600),
        "rear_tone": tone_loop(1900),
        "alert": alert(),
    }


def write_wav(path: Path, signal: np.ndarray) -> None:
    samples = np.round(np.clip(signal, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(samples.tobytes())


def main(argv: list) -> None:
    out_dir = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, signal in recipes().items():
        write_wav(out_dir / f"{name}.wav", signal)


if __name__ == "__main__":
    main(sys.argv)
