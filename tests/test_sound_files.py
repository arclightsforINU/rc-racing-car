import os
import wave

import pytest

from carlink.sound import SOUNDS_DIR, SOUND_NAMES, NullAudio, PygameAudio, open_audio

LOOPS = ("engine_low", "engine_mid", "engine_high", "horn", "rear_tone")


def read_wav(path):
    with wave.open(str(path), "rb") as wav:
        params = wav.getparams()
        return params, wav.readframes(params.nframes)


@pytest.mark.parametrize("name", SOUND_NAMES)
def test_every_sound_the_planner_uses_exists_as_16_bit_mono_wav(name):
    params, data = read_wav(SOUNDS_DIR / f"{name}.wav")
    assert (params.nchannels, params.sampwidth, params.framerate) == (1, 2, 44100)
    assert params.nframes > 0 and any(data)


@pytest.mark.parametrize("name", LOOPS)
def test_loops_are_whole_seconds(name):
    params, _ = read_wav(SOUNDS_DIR / f"{name}.wav")
    assert params.nframes == 44100


def test_committed_files_match_the_generator(tmp_path):
    np = pytest.importorskip("numpy")
    from carlink.sounds import generate_sounds
    generate_sounds.main(["generate_sounds", str(tmp_path)])
    for name in SOUND_NAMES:
        _, committed = read_wav(SOUNDS_DIR / f"{name}.wav")
        _, fresh = read_wav(tmp_path / f"{name}.wav")
        a = np.frombuffer(committed, dtype="<i2").astype(int)
        b = np.frombuffer(fresh, dtype="<i2").astype(int)
        assert len(a) == len(b) and np.max(np.abs(a - b)) <= 2, name


def test_open_audio_explains_why_it_is_silent_with_the_dummy_driver(monkeypatch):
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    audio, reason = open_audio()
    assert isinstance(audio, NullAudio) and reason == "SDL_AUDIODRIVER=dummy"


def test_pygame_audio_loads_and_drives_all_sounds(monkeypatch):
    pygame = pytest.importorskip("pygame")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    try:
        audio = PygameAudio(pygame.mixer)
        for name in SOUND_NAMES:
            audio.play(name)
        audio.start_loop("engine_low")
        audio.set_volume("engine_low", 0.5)
        audio.stop_loop("engine_low")
    finally:
        pygame.mixer.quit()
