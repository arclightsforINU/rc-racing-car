"""Writes every sound of carlink/sound.py as a 16-bit mono WAV file (numpy only, no downloads).

    python generate_sounds.py [output_dir]      # default: the folder of this script

Every cue is synthesised here, so the program has one sound family: one tuning (D major
pentatonic), one bell timbre and one reverb impulse response, kept restrained in the way a quiet
luxury car cue is: few notes, soft attacks, long decays, nothing shrill. Loops use whole numbers
of cycles per second over a one-second length, and their noise is built in the frequency domain,
so every loop is seamless. The drive sounds themselves are made as they play (carlink/drive_voice.py);
their start and stop sounds are played through the same voices here, so they lead into and out of them. Changing a recipe here means regenerating and committing the WAV
files; the table printed at the end shows each file's length, peak and loudness.

Levels: each sound is scaled to the loudness of its group in LEVEL_GROUPS. Loudness is a simple
LUFS approximation: ITU-R BS.1770 K-weighting (applied to the spectrum), mean square over 100 ms
blocks, the blocks below -70 LUFS or 10 LU under the average dropped. The peak stays under
PEAK_CEILING_DBFS, so nothing clips even before the planner's volume scaling.
"""
from __future__ import annotations

import sys
import wave
from pathlib import Path
from typing import Dict, Sequence, Tuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # carlink, when run as a script
from carlink.drive_voice import (MISSION_R, MISSION_R_SOFT, ElectricTone, ElectricVoice, EngineVoice,  # noqa: E402
                                 perform, read_recording)
from carlink.sound import IDLE_REVS  # noqa: E402

RATE = 44100
SEED = 20261209
PEAK_CEILING_DBFS = -1.0
# The touch sounds in ui/ are Kenney's CC0 files, only levelled here. The planner plays them at
# UI_LEVEL (0.45, -6.9 dB), which puts them under the quietest group below.
TOUCH_LUFS = -20.0

D4_HZ = 293.66
D, E, FS, A = 0, 2, 4, 7  # semitones above D; with B (9) the D major pentatonic scale


def hz(degree: int, octave: int = 4) -> float:
    return D4_HZ * 2.0 ** (octave - 4 + degree / 12)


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


def swell(seconds: float, attack_s: float, release_s: float) -> np.ndarray:
    t = time_axis(seconds)
    rise = np.sin(0.5 * np.pi * np.clip(t / attack_s, 0, 1)) ** 2
    fall = np.sin(0.5 * np.pi * np.clip((seconds - t) / release_s, 0, 1)) ** 2
    return rise * fall


def fit(signal: np.ndarray, seconds: float, fade_s: float) -> np.ndarray:
    """Cuts or zero-pads to `seconds`, fading the end out so a long tail does not end on a click."""
    out = np.zeros(int(round(seconds * RATE)))
    count = min(len(out), len(signal))
    out[:count] = signal[:count]
    window = np.sin(0.5 * np.pi * np.clip((len(out) - np.arange(len(out))) / (fade_s * RATE), 0, 1)) ** 2
    return out * window


def mix(parts: Sequence[Tuple[float, np.ndarray]]) -> np.ndarray:
    """parts: (start s, signal); later parts ring over earlier ones."""
    out = np.zeros(max(int(round(start * RATE)) + len(part) for start, part in parts))
    for start, part in parts:
        begin = int(round(start * RATE))
        out[begin:begin + len(part)] += part
    return out


def periodic_noise(rng: np.random.RandomState, seconds: int, low_hz: int, high_hz: int) -> np.ndarray:
    """Noise limited to low_hz..high_hz that repeats exactly every `seconds`."""
    length = seconds * RATE
    spectrum = np.zeros(length // 2 + 1, dtype=complex)
    bins = np.arange(low_hz * seconds, high_hz * seconds)
    spectrum[bins] = np.exp(2j * np.pi * rng.random_sample(len(bins)))
    return np.fft.irfft(spectrum, n=length)


def noise_burst(seed: int, seconds: float, low_hz: int, high_hz: int, decay_s: float) -> np.ndarray:
    t = time_axis(seconds)
    return periodic_noise(np.random.RandomState(SEED + seed), 1, low_hz, high_hz)[:len(t)] * np.exp(-t / decay_s)


def chirp_phase(start_hz: float, end_hz: float, seconds: float) -> np.ndarray:
    """Phase of a tone gliding exponentially (equal musical steps per second) between two pitches."""
    rate = np.log(end_hz / start_hz) / seconds
    return 2 * np.pi * start_hz * np.expm1(rate * time_axis(seconds)) / rate


def stack(phase: np.ndarray, levels: Sequence[float]) -> np.ndarray:
    """A tone and its harmonics (levels[0] is the fundamental) on one phase."""
    return sum(level * np.sin(k * phase) for k, level in enumerate(levels, 1))


# ---------- the family: one bell, one pad, one room ----------

# (frequency ratio, level, decay share). The detuned second partial beats slowly, which is the shimmer.
BELL_PARTIALS = ((1.0, 1.0, 1.0), (1.003, 0.35, 1.0), (2.0, 0.30, 0.55), (3.01, 0.10, 0.35), (4.2, 0.05, 0.20))
PAD_HARMONICS = (1.0, 0.55, 0.30, 0.15, 0.07)
PAD_DETUNE = 0.0015
REVERB_SEED = SEED + 1
REVERB_PREDELAY_S = 0.015


def bell(freq: float, decay_s: float, level: float = 1.0) -> np.ndarray:
    """A soft struck bell that rings for six decay times."""
    t = time_axis(6 * decay_s)
    tone = sum(amp * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t / (decay_s * share))
               for ratio, amp, share in BELL_PARTIALS)
    return level * ramp(tone, 0.004)


def pad(freqs: Sequence[float], seconds: float, attack_s: float, release_s: float) -> np.ndarray:
    """A chord of slightly detuned voices, at a level that does not depend on how many there are."""
    t = time_axis(seconds)
    voices = sum(level * np.sin(2 * np.pi * freq * k * (1 + detune) * t)
                 for freq in freqs for k, level in enumerate(PAD_HARMONICS, 1) for detune in (-PAD_DETUNE, PAD_DETUNE))
    return voices * swell(seconds, attack_s, release_s) / np.sqrt(len(freqs))


def impulse_response(rt60_s: float) -> np.ndarray:
    """Dark noise that decays 60 dB in rt60_s, with the bright part dying three times faster."""
    t = time_axis(rt60_s)
    noise = np.random.RandomState(REVERB_SEED).standard_normal(len(t))
    freqs = np.fft.rfftfreq(len(t), 1 / RATE)
    dark = np.fft.irfft(np.fft.rfft(noise) / (1 + (freqs / 2500) ** 4), len(t))
    decay = 10.0 ** (-3.0 * t / rt60_s)
    response = dark * decay + 0.4 * (noise - dark) * decay ** 3
    response[:int(REVERB_PREDELAY_S * RATE)] = 0
    return response / np.sqrt(np.sum(response ** 2))


def room(signal: np.ndarray, rt60_s: float, wet: float, tail_s: float) -> np.ndarray:
    """The dry sound plus `wet` of its reverb, lengthened by tail_s."""
    response = impulse_response(rt60_s)
    size = 1 << (len(signal) + len(response)).bit_length()
    reverb = np.fft.irfft(np.fft.rfft(signal, size) * np.fft.rfft(response, size), size)
    out = reverb[:len(signal) + int(tail_s * RATE)] * wet
    out[:len(signal)] += signal
    return out


# ---------- start-up, session and alert sounds ----------

def startup() -> np.ndarray:
    """About 3 s: a warm low chord swells in, a slow glide rises two octaves, a soft bell and a shimmer
    arrive on top, and a long tail rings out."""
    chord = pad([hz(D, 2), hz(A, 2), hz(D, 3), hz(FS, 3), hz(A, 3), hz(E, 4)], 2.6, 1.7, 0.9)
    glide = stack(chirp_phase(hz(D, 3), hz(D, 5), 2.0), (1.0, 0.3)) * np.sin(np.pi * time_axis(2.0) / 2.0) ** 2
    dry = mix([(0.0, 0.6 * chord), (0.3, 0.5 * glide),
               (1.6, bell(hz(A, 5), 0.45, 0.5)), (1.85, bell(hz(D, 6), 0.55, 0.45)),
               (2.1, bell(hz(A, 6), 0.4, 0.12))])
    return fit(room(dry, 2.6, 0.6, 1.0), 3.7, 1.0)


def welcome() -> np.ndarray:
    notes = [(0.0, bell(hz(A, 4), 0.35)), (0.13, bell(hz(D, 5), 0.38)),
             (0.26, bell(hz(FS, 5), 0.40)), (0.42, bell(hz(A, 5), 0.5))]
    dry = mix([(0.0, 0.3 * pad([hz(D, 3), hz(A, 3), hz(D, 4)], 1.6, 0.35, 0.9)), *notes])
    return fit(room(dry, 1.6, 0.45, 0.6), 2.2, 0.7)


def greet() -> np.ndarray:
    dry = mix([(0.0, bell(hz(FS, 5), 0.3)), (0.15, bell(hz(A, 5), 0.4))])
    return fit(room(dry, 1.0, 0.4, 0.3), 1.3, 0.4)


def goodbye() -> np.ndarray:
    notes = [(0.0, bell(hz(A, 5), 0.35)), (0.17, bell(hz(FS, 5), 0.38)), (0.36, bell(hz(D, 5), 0.5))]
    dry = mix([(0.0, 0.25 * pad([hz(D, 3), hz(A, 3)], 1.5, 0.2, 1.1)), *notes])
    return fit(room(dry, 1.6, 0.45, 0.6), 2.0, 0.7)


def knock(freq: float, decay_s: float, bend: float = 0.9) -> np.ndarray:
    """A muted low pulse whose pitch sags; its harmonics keep it audible on laptop speakers."""
    t = time_axis(6 * decay_s)
    tone = stack(chirp_phase(freq, freq * bend, 6 * decay_s), (1.0, 0.5, 0.25))
    return ramp(tone * np.exp(-t / decay_s), 0.004)


def denied() -> np.ndarray:
    dry = mix([(0.0, knock(hz(A, 3), 0.07)), (0.17, knock(hz(D, 3), 0.09))])
    return fit(room(dry, 0.6, 0.3, 0.3), 0.9, 0.3)


def locked() -> np.ndarray:
    pulses = [(0.2 * i, knock(hz(D, 3), 0.08)) for i in range(3)]
    dry = mix([*pulses, (0.4, 0.3 * pad([hz(D, 2), hz(A, 2)], 1.0, 0.1, 0.8))])
    return fit(room(dry, 0.8, 0.35, 0.4), 1.5, 0.5)


def chime() -> np.ndarray:
    """Caution: one soft bell and its octave."""
    dry = mix([(0.0, bell(hz(A, 5), 0.3)), (0.0, bell(hz(A, 6), 0.15, 0.3))])
    return fit(room(dry, 0.9, 0.35, 0.4), 1.4, 0.4)


def alert() -> np.ndarray:
    """Warning: three rising bell pairs, brighter and closer together than any other cue."""
    strikes = [(0.34 * i + offset, bell(hz(note, 5 if note == A else 6), 0.14))
               for i in range(3) for note, offset in ((A, 0.0), (D, 0.09))]
    return fit(room(mix(strikes), 0.6, 0.3, 0.3), 1.5, 0.3)


def ready() -> np.ndarray:
    """Ignition on: a soft D-A-D bell chord."""
    dry = mix([(0.0, bell(hz(D, 5), 0.4)), (0.03, bell(hz(A, 5), 0.35, 0.8)), (0.06, bell(hz(D, 6), 0.3, 0.6))])
    return fit(room(dry, 0.9, 0.35, 0.4), 1.4, 0.4)


def power_down() -> np.ndarray:
    """Ignition off: the bell family falling A-E-D."""
    dry = mix([(0.0, bell(hz(A, 5), 0.3)), (0.16, bell(hz(E, 5), 0.32)), (0.34, bell(hz(D, 5), 0.45))])
    return fit(room(dry, 1.2, 0.4, 0.5), 1.8, 0.5)


def reverse() -> np.ndarray:
    """Entering R: a repeated soft bell, so it reads as 'backing' and not as a notification."""
    dry = mix([(0.0, bell(hz(E, 5), 0.18)), (0.17, bell(hz(E, 5), 0.2))])
    return fit(room(dry, 0.5, 0.25, 0.2), 1.0, 0.3)


# ---------- small sounds ----------

def shift() -> np.ndarray:
    t = time_axis(0.09)
    soft_knock = np.sin(2 * np.pi * 330 * t) * np.exp(-t / 0.012)
    return ramp(normalize(soft_knock + 0.8 * noise_burst(2, 0.09, 1500, 5000, 0.003), 0.6), 0.001)


def relay(freq: float, decay_s: float, seconds: float, seed: int) -> np.ndarray:
    t = time_axis(seconds)
    click = np.sin(2 * np.pi * freq * t) * np.exp(-t / decay_s)
    return ramp(normalize(click + 0.4 * noise_burst(seed, seconds, 2000, 6000, 0.002), 0.5), 0.001)


def horn() -> np.ndarray:
    t = time_axis(1.0)
    tones = sum(np.sin(2 * np.pi * freq * k * t) / k for freq in (392, 494) for k in (1, 3, 5))
    return normalize(tones, 0.5)


def rear_beep(freq: float) -> np.ndarray:
    t = time_axis(0.11)
    tone = np.sin(2 * np.pi * freq * t) + 0.12 * np.sin(4 * np.pi * freq * t)
    return tone * swell(0.11, 0.008, 0.02)


def tone_loop(freq: int) -> np.ndarray:
    t = time_axis(1.0)
    return 0.5 * (np.sin(2 * np.pi * freq * t) + 0.12 * np.sin(4 * np.pi * freq * t))


# ---------- drive sound: engine and electric motor ----------

VOICE_BLOCK = 256


def score_times(seconds: float) -> np.ndarray:
    """The start of each block of a voice's score over seconds."""
    return np.arange(int(seconds * RATE / VOICE_BLOCK)) * VOICE_BLOCK / RATE


def engine_voice() -> EngineVoice:
    return EngineVoice(*read_recording("engine.wav"))


def engine_start() -> np.ndarray:
    """Starter cranking in pulses, then the engine catches with a rev blip that settles at idle."""
    crank_s, catch_s = 0.85, 0.9
    harmonics = (1.0, 0.6, 0.45, 0.3, 0.2, 0.15)
    t = time_axis(crank_s)
    pulse = (0.55 + 0.45 * np.sin(2 * np.pi * (9 * t + 2 * t ** 2))) ** 2
    crank = stack(2 * np.pi * (55 * t + 20 * t ** 2), harmonics) * pulse * swell(crank_s, 0.1, 0.05)
    after = score_times(catch_s)
    blip = (after / 0.12).clip(0, 1) * np.exp(-np.maximum(after - 0.12, 0) / 0.22)
    catch = perform(engine_voice(), [(IDLE_REVS + 0.4 * b, b, 1.0) for b in blip], VOICE_BLOCK)
    catch = catch * swell(len(catch) / RATE, 0.02, 0.3)
    return fit(mix([(0.0, 0.5 * normalize(crank, 1.0)), (crank_s - 0.05, normalize(catch, 1.0))]),
               crank_s + catch_s, 0.15)


def engine_stop() -> np.ndarray:
    """The engine running down from idle as the ignition goes off."""
    t = score_times(1.0)
    return perform(engine_voice(), [(IDLE_REVS - 0.4 * s ** 0.7, 0.0, np.exp(-s / 0.35)) for s in t], VOICE_BLOCK)


def motor_start(tone: ElectricTone) -> np.ndarray:
    """The motor spins up under power, as a racer's does on a blip at the line, and coasts back to rest."""
    t = score_times(1.2)
    spin = 0.4 * (t / 0.45).clip(0, 1) ** 1.5 * np.exp(-np.maximum(t - 0.45, 0) / 0.25)
    score = [(s, float(at < 0.45), 1.0) for s, at in zip(spin, t)]
    return fit(room(perform(ElectricVoice(tone), score, VOICE_BLOCK), 0.5, 0.25, 0.3), 1.5, 0.3)


def motor_stop(tone: ElectricTone) -> np.ndarray:
    """The motor's whine winding down as the power goes off."""
    t = score_times(1.1)
    score = [(0.25 * np.exp(-at / 0.3), 0.0, np.exp(-at / 0.45)) for at in t]
    return fit(room(perform(ElectricVoice(tone), score, VOICE_BLOCK), 0.5, 0.25, 0.3), 1.4, 0.3)


# Group loudness in LUFS; the planner's volumes scale from here. Alerts are loudest, the small
# mechanical sounds quietest; the drive voices (drive_voice) sit at -22, under the cues they accompany.
LEVEL_GROUPS: Dict[str, Tuple[float, Tuple[str, ...]]] = {
    "alarm": (-15.0, ("alert", "horn")),
    "cue": (-18.0, ("chime", "ready", "power_down", "reverse", "welcome", "greet", "goodbye", "denied", "locked",
                    "rear_beep_slow", "rear_beep_fast", "rear_tone")),
    "swell": (-20.0, ("startup", "engine_start", "engine_stop", "motor_start", "motor_stop", "motor_start_soft",
                      "motor_stop_soft")),
    "detail": (-26.0, ("shift", "turn_tick", "turn_tock")),
}
TARGET_LUFS = {name: lufs for lufs, names in LEVEL_GROUPS.values() for name in names}


def recipes() -> Dict[str, np.ndarray]:
    """Every sound at an arbitrary level; levelled() scales them."""
    return {
        "startup": startup(),
        "ready": ready(),
        "power_down": power_down(),
        "engine_start": engine_start(),
        "engine_stop": engine_stop(),
        "motor_start": motor_start(MISSION_R),
        "motor_stop": motor_stop(MISSION_R),
        "motor_start_soft": motor_start(MISSION_R_SOFT),
        "motor_stop_soft": motor_stop(MISSION_R_SOFT),
        "shift": shift(),
        "reverse": reverse(),
        "horn": horn(),
        "turn_tick": relay(hz(D, 7), 0.004, 0.03, 5),
        "turn_tock": relay(hz(D, 6), 0.007, 0.04, 6),
        "rear_beep_slow": rear_beep(hz(A, 5)),
        "rear_beep_fast": rear_beep(hz(D, 6)),
        "rear_tone": tone_loop(round(hz(D, 6))),
        "alert": alert(),
        "chime": chime(),
        "welcome": welcome(),
        "denied": denied(),
        "locked": locked(),
        "goodbye": goodbye(),
        "greet": greet(),
    }


# ---------- loudness ----------

def _biquad_response(b: Tuple[float, float, float], a: Tuple[float, float, float], freqs: np.ndarray) -> np.ndarray:
    z = np.exp(-2j * np.pi * freqs / RATE)
    return (b[0] + b[1] * z + b[2] * z ** 2) / (a[0] + a[1] * z + a[2] * z ** 2)


def k_weighting(freqs: np.ndarray) -> np.ndarray:
    """Magnitude of the BS.1770 pre-filter: a high shelf of about +4 dB above 1.7 kHz, then a 38 Hz
    high-pass. The two stages are designed at RATE with the bilinear transform from the standard's
    analogue prototype (the constants are the ones the standard's 48 kHz coefficients come from)."""
    shelf_hz, shelf_q, shelf_db = 1681.9744509555319, 0.7071752369554196, 3.999843853973347
    high = 10 ** (shelf_db / 20)
    band = high ** 0.4996667741545416
    k = np.tan(np.pi * shelf_hz / RATE)
    norm = 1 + k / shelf_q + k * k
    shelf = _biquad_response(((high + band * k / shelf_q + k * k) / norm, 2 * (k * k - high) / norm,
                              (high - band * k / shelf_q + k * k) / norm),
                             (1.0, 2 * (k * k - 1) / norm, (1 - k / shelf_q + k * k) / norm), freqs)
    pass_hz, pass_q = 38.13547087613982, 0.5003270373253953
    k = np.tan(np.pi * pass_hz / RATE)
    norm = 1 + k / pass_q + k * k
    high_pass = _biquad_response((1.0, -2.0, 1.0), (1.0, 2 * (k * k - 1) / norm, (1 - k / pass_q + k * k) / norm), freqs)
    return np.abs(shelf * high_pass)


def loudness_lufs(signal: np.ndarray) -> float:
    weighted = np.fft.irfft(np.fft.rfft(signal) * k_weighting(np.fft.rfftfreq(len(signal), 1 / RATE)), len(signal))
    size = min(len(weighted), RATE // 10)
    blocks = weighted[:len(weighted) // size * size].reshape(-1, size)
    energy = np.mean(blocks ** 2, axis=1)
    energy = energy[energy > 10 ** (-70 / 10)]
    kept = energy[energy >= np.mean(energy) / 10]
    return -0.691 + 10 * np.log10(np.mean(kept))


def peak_dbfs(signal: np.ndarray) -> float:
    return 20 * np.log10(np.max(np.abs(signal)))


def at_loudness(signal: np.ndarray, lufs: float) -> np.ndarray:
    return signal * 10 ** ((lufs - loudness_lufs(signal)) / 20)


def levelled(name: str, signal: np.ndarray) -> np.ndarray:
    """Scales the sound to its group's loudness; refuses a recipe whose peak would pass the ceiling."""
    out = at_loudness(signal, TARGET_LUFS[name])
    if peak_dbfs(out) > PEAK_CEILING_DBFS:
        raise ValueError(f"{name}: peak {peak_dbfs(out):.1f} dBFS at {TARGET_LUFS[name]} LUFS; soften the recipe")
    return out


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wav:
        return np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2") / 32768.0


def write_wav(path: Path, signal: np.ndarray) -> None:
    samples = np.round(np.clip(signal, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(samples.tobytes())


def report(name: str, signal: np.ndarray) -> None:
    print(f"{name:16s} {len(signal) / RATE:8.2f} {peak_dbfs(signal):9.1f} {loudness_lufs(signal):7.1f}")


def main(argv: list) -> None:
    out_dir = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"{'sound':16s} {'length s':>8s} {'peak dBFS':>9s} {'LUFS':>7s}")
    for name, raw in recipes().items():
        signal = levelled(name, raw)
        write_wav(out_dir / f"{name}.wav", signal)
        report(name, signal)
    for path in sorted((out_dir / "ui").glob("*.wav")):
        signal = at_loudness(read_wav(path), TOUCH_LUFS)
        write_wav(path, signal)
        report(f"ui/{path.stem}", signal)


if __name__ == "__main__":
    main(sys.argv)
