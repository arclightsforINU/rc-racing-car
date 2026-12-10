"""Drive sounds made as they play, so their pitch follows the revs in one smooth sweep, as a racing game's
does. A voice turns (revs, load, level) into the next block of samples: the electric voice synthesises
its sound, the engine voice reads a recording at a varying speed. DriveMix sums the voices for the stream
that sound.PygameAudio keeps feeding to the mixer. Pure numpy, so it is tested without a sound device.

The electric voice is modelled on the Porsche Mission R, an electric GT racer whose sound is its
drivetrain itself: the e-motor's whine, rising with the road speed in one long sweep (it has one gear),
and the whine of its straight-cut gears, which grows with the torque and rattles at the shaft rate.
Under them a low body comes in with the throttle, and wind grows with the speed. Its soft tone is the same
drivetrain with the upper partials turned down: the motor's third and fifth orders, the gear mesh (the
highest whine) and the throttle's grit, which adds harmonics of its own.
"""
from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Protocol, Sequence, Tuple

import numpy as np

RATE = 44100
RECORDINGS_DIR = Path(__file__).resolve().parent / "sounds" / "recordings"
# Off the throttle a voice is at this share of its loudness, full at full throttle.
THROTTLE_FLOOR = 0.6

# Electric: the motor whine from a crawl to the top speed, its strongest orders, the gear mesh (a ratio
# that is not a whole number, so the two whines stay apart), and the shaft rate the mesh rattles at.
MOTOR_LOW_HZ = 130.0
MOTOR_HIGH_HZ = 1500.0
GEAR_MESH = 2.71
GEAR_RATTLE = 0.3
SHAFT_DIVIDER = 6.0
STANDBY = 0.12          # the motor's hum at a standstill, of its level on the move
# The electric voice's parts, before the soft clipping: motor whine, gear mesh, low body, wind.
WHINE_LEVEL = 0.5
BODY_LEVEL = 0.45
WIND_LEVEL = 0.2
GRIT = 2.5              # how much harder the soft clipping bites at full throttle


@dataclass(frozen=True)
class ElectricTone:
    orders: Tuple[Tuple[int, float], ...]   # the motor whine's orders and their amplitudes
    mesh_level: float
    grit: float
    gain: float             # -22 LUFS at full speed and throttle, as the other loops (tests/test_drive_voice.py)


MISSION_R = ElectricTone(((1, 1.0), (2, 0.4), (3, 0.22), (5, 0.08)), mesh_level=0.35, grit=GRIT, gain=0.31)
MISSION_R_SOFT = ElectricTone(((1, 1.0), (2, 0.4), (3, 0.1), (5, 0.02)), mesh_level=0.2, grit=1.2, gain=0.255)

# Engine: idle (revs 0) to the limiter (revs 1) in octaves of the recording's pitch, and the crossfade
# that makes the recording loop without a seam. Read up to 2 ** ENGINE_OCTAVES times as fast, the recording
# keeps only what stays under the Nyquist frequency at that speed, so nothing folds back as a hiss.
ENGINE_OCTAVES = 2.0
LOOP_XFADE_S = 0.03
ENGINE_GAIN = 0.57


class Voice(Protocol):
    sounding: bool

    def render(self, frames: int, revs: float, load: float, level: float) -> np.ndarray: ...


class _Controls:
    """revs, load and level glide from their last values to the new ones across a block, so a change
    never clicks; a voice that was silent starts at the new revs and load, from no level."""

    def __init__(self) -> None:
        self._last: Optional[np.ndarray] = None

    @property
    def sounding(self) -> bool:
        return self._last is not None and self._last[2] > 0

    def __call__(self, frames: int, revs: float, load: float, level: float) -> np.ndarray:
        target = np.array([revs, load, level], dtype=float)
        start = self._last if self.sounding else target * (1.0, 1.0, 0.0)
        self._last = target
        t = np.arange(1, frames + 1) / frames
        return start[:, None] + (target - start)[:, None] * t


class _Oscillator:
    """A phase that carries on from block to block at a frequency that may change every sample."""

    def __init__(self, rate: int) -> None:
        self._rate = rate
        self._phase = 0.0

    def __call__(self, hz: np.ndarray) -> np.ndarray:
        phase = self._phase + 2 * np.pi / self._rate * np.cumsum(hz)
        self._phase = float(phase[-1] % (2 * np.pi))
        return phase


class _Looped:
    """Reads a seamless loop round and round at a speed that may change every sample (1 = as stored)."""

    def __init__(self, samples: np.ndarray) -> None:
        self._length = len(samples)
        self._wrapped = np.append(samples, samples[0])
        self._at = 0.0

    def __call__(self, speed: np.ndarray) -> np.ndarray:
        position = self._at + np.cumsum(speed)
        self._at = float(position[-1] % self._length)
        return np.interp(position % self._length, np.arange(self._length + 1), self._wrapped)


def seamless(signal: np.ndarray, xfade: int) -> np.ndarray:
    """signal less its last xfade samples, which are faded into its start, so it loops without a seam."""
    length = len(signal) - xfade
    out = signal[:length].copy()
    t = np.linspace(0.0, 1.0, xfade, endpoint=False)
    out[:xfade] = signal[:xfade] * np.sin(0.5 * np.pi * t) + signal[length:] * np.cos(0.5 * np.pi * t)
    return out


def band_noise(seconds: float, low_hz: float, high_hz: float, rate: int, seed: int) -> np.ndarray:
    """Noise limited to a band, periodic over its length, peak 1."""
    n = int(seconds * rate)
    spectrum = np.fft.rfft(np.random.RandomState(seed).randn(n))
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    spectrum[(freqs < low_hz) | (freqs > high_hz)] = 0
    out = np.fft.irfft(spectrum, n)
    return out / np.abs(out).max()


def low_pass(loop: np.ndarray, cutoff_hz: float, rate: int) -> np.ndarray:
    """A loop without what is above cutoff_hz; done on the whole loop at once, so it stays seamless."""
    spectrum = np.fft.rfft(loop)
    spectrum[np.fft.rfftfreq(len(loop), 1.0 / rate) > cutoff_hz] = 0
    return np.fft.irfft(spectrum, len(loop))


def saturate(signal: np.ndarray, load: np.ndarray, grit: float) -> np.ndarray:
    """Soft clipping that bites harder on the throttle, so pressing adds grit; quiet parts pass unchanged."""
    drive = 1.0 + grit * load
    return np.tanh(drive * signal) / drive


def throttle_level(load: np.ndarray) -> np.ndarray:
    return THROTTLE_FLOOR + (1.0 - THROTTLE_FLOOR) * load


class ElectricVoice:
    """revs: road speed over the top speed, 0 at a standstill (an electric motor has no idle)."""

    def __init__(self, tone: ElectricTone, rate: int = RATE) -> None:
        self._tone = tone
        self._controls = _Controls()
        self._motor = [(_Oscillator(rate), order, amp) for order, amp in tone.orders]
        self._gear = _Oscillator(rate)
        self._shaft = _Oscillator(rate)
        self._body = _Oscillator(rate)
        self._wind = _Looped(band_noise(2.0, 300, 3000, rate, 20261209))

    @property
    def sounding(self) -> bool:
        return self._controls.sounding

    def render(self, frames: int, revs: float, load: float, level: float) -> np.ndarray:
        spin, load_, level_ = self._controls(frames, revs, load, level)
        hz = MOTOR_LOW_HZ + (MOTOR_HIGH_HZ - MOTOR_LOW_HZ) * spin
        motion = np.sqrt(spin)
        whine = sum(amp * np.sin(osc(order * hz)) for osc, order, amp in self._motor)
        mesh = (np.sin(self._gear(GEAR_MESH * hz)) * (1.0 + GEAR_RATTLE * np.sin(self._shaft(hz / SHAFT_DIVIDER))))
        body = np.sin(self._body(hz / 2))
        signal = (WHINE_LEVEL * (STANDBY + (1.0 - STANDBY) * motion) * whine
                  + self._tone.mesh_level * motion * (0.2 + 0.8 * load_) * mesh
                  + BODY_LEVEL * motion * load_ * body
                  + WIND_LEVEL * spin ** 2 * self._wind(np.ones(frames)))
        return self._tone.gain * level_ * throttle_level(load_) * saturate(0.7 * signal, load_, self._tone.grit)


class EngineVoice:
    """revs: IDLE_REVS at idle up to 1 at the limiter; the recording plays an octave higher every half."""

    def __init__(self, recording: np.ndarray, recording_rate: int = RATE, rate: int = RATE) -> None:
        self._controls = _Controls()
        loop = low_pass(seamless(recording, int(LOOP_XFADE_S * recording_rate)),
                        recording_rate / 2 / 2 ** ENGINE_OCTAVES, recording_rate)
        self._read = _Looped(loop / np.abs(loop).max())
        self._step = recording_rate / rate

    @property
    def sounding(self) -> bool:
        return self._controls.sounding

    def render(self, frames: int, revs: float, load: float, level: float) -> np.ndarray:
        revs_, load_, level_ = self._controls(frames, revs, load, level)
        signal = self._read(self._step * 2 ** (ENGINE_OCTAVES * revs_))
        return ENGINE_GAIN * level_ * throttle_level(load_) * saturate(0.35 * signal, load_, GRIT)


def read_recording(name: str) -> Tuple[np.ndarray, int]:
    """A mono 16-bit recording in RECORDINGS_DIR as (samples -1..1, rate)."""
    with wave.open(str(RECORDINGS_DIR / name), "rb") as wav:
        return np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2") / 32768.0, wav.getframerate()


def make_voices(rate: int = RATE) -> Dict[str, Voice]:
    """The voices by the name sound.DRIVE_SOUNDS gives them."""
    recording, recording_rate = read_recording("engine.wav")
    return {"engine": EngineVoice(recording, recording_rate, rate), "electric": ElectricVoice(MISSION_R, rate),
            "electric_soft": ElectricVoice(MISSION_R_SOFT, rate)}


def perform(voice: Voice, score: Sequence[Tuple[float, float, float]], block: int = 256) -> np.ndarray:
    """Plays a voice through a score of (revs, load, level), one entry per block: the start and stop sounds
    are made this way, so they sound like the voice they lead into or out of."""
    return np.concatenate([voice.render(block, *controls) for controls in score])


class DriveMix:
    """The voice the planner wants, at its revs, load and volume; a voice that is switched away from fades
    out over one block while the new one fades in. set() may come from another thread than next_block()."""

    def __init__(self, voices: Dict[str, Voice]) -> None:
        self._voices = voices
        self._wanted: Tuple[Optional[str], float, float, float] = (None, 0.0, 0.0, 0.0)

    def set(self, voice: Optional[str], revs: float, load: float, volume: float) -> None:
        self._wanted = (voice, revs, load, volume)

    def next_block(self, frames: int) -> Optional[np.ndarray]:
        """The next frames samples, or None when every voice is silent and has faded out."""
        name, revs, load, volume = self._wanted
        blocks = [voice.render(frames, revs, load, volume if key == name else 0.0)
                  for key, voice in self._voices.items() if voice.sounding or (key == name and volume > 0)]
        return np.sum(blocks, axis=0) if blocks else None
