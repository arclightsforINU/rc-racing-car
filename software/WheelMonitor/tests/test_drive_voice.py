import numpy as np
import pytest

from carlink.drive_voice import MISSION_R, DriveMix, ElectricVoice, make_voices, perform
from carlink.sounds import generate_sounds as gen

BLOCK = 1764    # 40 ms


def play(voice, revs, load, level=1.0, blocks=25):
    """Steady controls for a second, the first block (the fade-in) left out."""
    return np.concatenate([voice.render(BLOCK, revs, load, level) for _ in range(blocks)])[BLOCK:]


def centroid_hz(x):
    spectrum = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    freqs = np.fft.rfftfreq(len(x), 1 / gen.RATE)
    return float((spectrum * freqs).sum() / spectrum.sum())


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)))


@pytest.mark.parametrize("name, low, high", [("electric", 0.3, 0.9), ("electric_soft", 0.3, 0.9),
                                                 ("engine", 0.2, 0.9)])
def test_the_pitch_rises_with_the_revs(name, low, high):
    assert centroid_hz(play(make_voices()[name], high, 1.0)) > 1.5 * centroid_hz(play(make_voices()[name], low, 1.0))


@pytest.mark.parametrize("name", ["electric", "electric_soft", "engine"])
def test_the_voice_is_louder_on_the_throttle_at_the_same_revs(name):
    assert rms(play(make_voices()[name], 0.5, 1.0)) > 1.3 * rms(play(make_voices()[name], 0.5, 0.0))


@pytest.mark.parametrize("name", ["electric", "electric_soft", "engine"])
def test_full_revs_and_throttle_are_at_the_drive_loudness(name):
    assert gen.loudness_lufs(play(make_voices()[name], 1.0, 1.0)) == pytest.approx(-16.0, abs=1.0)
    assert gen.peak_dbfs(play(make_voices()[name], 1.0, 1.0)) < gen.PEAK_CEILING_DBFS


def test_the_soft_electric_voice_has_half_the_highs_of_the_electric_one():
    def highs(name):
        x = play(make_voices()[name], 1.0, 1.0)
        power = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        return power[np.fft.rfftfreq(len(x), 1 / gen.RATE) > 3000].sum() / power.sum()
    assert highs("electric_soft") < highs("electric") / 2


def test_an_electric_motor_only_hums_at_a_standstill_and_whines_on_the_move():
    assert 0 < rms(play(ElectricVoice(MISSION_R), 0.0, 0.0)) < rms(play(ElectricVoice(MISSION_R), 0.5, 0.0)) / 5


@pytest.mark.parametrize("name", ["electric", "electric_soft", "engine"])
def test_a_steady_sound_is_the_same_made_in_blocks_or_at_once(name):
    """Every phase and read position carries on from block to block, so the joins cannot click."""
    whole = make_voices()[name]
    whole.render(BLOCK, 0.6, 0.5, 1.0)
    in_blocks = make_voices()[name]
    in_blocks.render(BLOCK, 0.6, 0.5, 1.0)
    a = whole.render(8 * 256, 0.6, 0.5, 1.0)
    b = np.concatenate([in_blocks.render(256, 0.6, 0.5, 1.0) for _ in range(8)])
    assert np.max(np.abs(a - b)) < 1e-6


@pytest.mark.parametrize("name", ["electric", "electric_soft", "engine"])
def test_a_voice_fades_in_from_nothing_and_out_to_nothing_within_a_block(name):
    voice = make_voices()[name]
    first = voice.render(BLOCK, 0.5, 1.0, 1.0)
    assert abs(first[0]) < 0.01 * np.abs(first).max() and voice.sounding
    last = voice.render(BLOCK, 0.5, 1.0, 0.0)
    assert abs(last[-1]) < 1e-9 and not voice.sounding


def test_the_mix_crossfades_a_switched_voice_and_stops_when_every_voice_has_faded():
    voices = make_voices()
    mix = DriveMix(voices)
    assert mix.next_block(256) is None
    mix.set("electric", 0.5, 1.0, 1.0)
    assert mix.next_block(256) is not None and voices["electric"].sounding
    mix.set("engine", 0.5, 1.0, 1.0)
    assert mix.next_block(256) is not None
    assert voices["engine"].sounding and not voices["electric"].sounding
    mix.set(None, 0.0, 0.0, 0.0)
    assert mix.next_block(256) is not None and mix.next_block(256) is None


def test_a_score_plays_block_by_block():
    out = perform(ElectricVoice(MISSION_R), [(0.2, 1.0, 1.0)] * 4, 256)
    assert len(out) == 4 * 256 and np.abs(out).max() > 0
