import time
import wave

import pytest

from carlink import settings
from carlink.sound import (DRIVE_SOUNDS, SOUND_FILES, SOUNDS_DIR, SOUND_NAMES, UI_LEVEL, UI_SOUNDS, VOICE_LANGUAGES,
                           VOICE_PROMPTS, NullAudio, PygameAudio, open_audio, voice_name)

LOOPS = ("horn", "rear_tone")


def read_wav(path):
    with wave.open(str(path), "rb") as wav:
        params = wav.getparams()
        return params, wav.readframes(params.nframes)


def samples(path):
    np = pytest.importorskip("numpy")
    return np.frombuffer(read_wav(path)[1], dtype="<i2").astype(float) / 32768.0


@pytest.mark.parametrize("name", list(SOUND_FILES))
def test_every_sound_the_planner_uses_exists_as_16_bit_mono_wav(name):
    params, data = read_wav(SOUND_FILES[name])
    assert (params.nchannels, params.sampwidth, params.framerate) == (1, 2, 44100)
    assert params.nframes > 0 and any(data)


def test_the_sound_folder_holds_exactly_the_sounds_the_planner_names():
    assert {path.stem for path in SOUNDS_DIR.glob("*.wav")} == set(SOUND_NAMES)
    assert {path.stem for path in (SOUNDS_DIR / "ui").glob("*.wav")} == set(UI_SOUNDS)
    for language in VOICE_LANGUAGES:
        assert {path.stem for path in (SOUNDS_DIR / "voice" / language).glob("*.wav")} == set(VOICE_PROMPTS)


def test_the_drive_sound_setting_and_the_planner_offer_the_same_choices():
    assert set(DRIVE_SOUNDS) == set(settings.DRIVE_SOUNDS)


@pytest.mark.parametrize("name", LOOPS)
def test_loops_are_whole_seconds(name):
    params, _ = read_wav(SOUNDS_DIR / f"{name}.wav")
    assert params.nframes == 44100


@pytest.mark.parametrize("name", LOOPS)
def test_loops_are_seamless_at_the_wrap(name):
    """The jump from the last sample to the first is no bigger than the steps inside the loop."""
    np = pytest.importorskip("numpy")
    x = samples(SOUNDS_DIR / f"{name}.wav")
    wrap = abs(x[0] - x[-1])
    assert wrap <= np.max(np.abs(np.diff(x))) * 1.05, name


def test_committed_files_match_the_generator(tmp_path):
    np = pytest.importorskip("numpy")
    from carlink.sounds import generate_sounds
    generate_sounds.main(["generate_sounds", str(tmp_path)])
    assert set(generate_sounds.recipes()) == set(SOUND_NAMES)
    for name in SOUND_NAMES:
        _, committed = read_wav(SOUNDS_DIR / f"{name}.wav")
        _, fresh = read_wav(tmp_path / f"{name}.wav")
        a = np.frombuffer(committed, dtype="<i2").astype(int)
        b = np.frombuffer(fresh, dtype="<i2").astype(int)
        assert len(a) == len(b) and np.max(np.abs(a - b)) <= 2, name


@pytest.mark.parametrize("name", SOUND_NAMES)
def test_every_generated_sound_is_at_its_groups_loudness_and_does_not_clip(name):
    pytest.importorskip("numpy")
    from carlink.sounds import generate_sounds as gen
    x = samples(SOUNDS_DIR / f"{name}.wav")
    assert gen.loudness_lufs(x) == pytest.approx(gen.TARGET_LUFS[name], abs=0.3)
    assert gen.peak_dbfs(x) <= gen.PEAK_CEILING_DBFS


def test_touch_sounds_are_levelled_and_play_under_every_car_sound():
    pytest.importorskip("numpy")
    from carlink.sounds import generate_sounds as gen
    quietest_car_sound = min(gen.TARGET_LUFS.values())
    for name in UI_SOUNDS:
        x = samples(SOUNDS_DIR / "ui" / f"{name}.wav")
        assert gen.loudness_lufs(x) == pytest.approx(gen.TOUCH_LUFS, abs=0.3), name
        assert gen.loudness_lufs(x) + 20 * __import__("math").log10(UI_LEVEL) < quietest_car_sound, name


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
        for name in LOOPS:
            audio.start_loop(name)
            audio.set_volume(name, 0.5)
            audio.stop_loop(name)
    finally:
        audio.close()


def eventually(condition, seconds=3.0):
    """Polls condition until it holds or seconds pass (a loaded test machine schedules threads late)."""
    end = time.monotonic() + seconds
    while time.monotonic() < end and not condition():
        time.sleep(0.02)
    return condition()


def test_pygame_audio_speaks_one_phrase_at_a_time_and_only_the_latest_waits(monkeypatch):
    """The dummy driver plays in real time, so the first phrase is still playing when the others arrive."""
    pygame = pytest.importorskip("pygame")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    pygame.mixer.set_num_channels(16)
    audio = PygameAudio(pygame.mixer)
    try:
        first, second, third = (voice_name("ko", prompt) for prompt in VOICE_PROMPTS[:3])
        audio.say(first)
        audio.say(second)
        audio.say(third)
        voice = pygame.mixer.Channel(1)
        assert voice.get_sound() is audio._sounds[first] and voice.get_queue() is audio._sounds[third]
        assert [i for i in range(2, 16) if pygame.mixer.Channel(i).get_busy()] == []
        audio.play("ready")                    # a one-shot never takes the voice channel
        assert voice.get_sound() is audio._sounds[first]
    finally:
        audio.close()


@pytest.mark.parametrize("voice", [drive.voice for drive in DRIVE_SOUNDS.values() if drive.voice])
def test_pygame_audio_streams_the_drive_voice_on_its_own_channel_until_it_is_silenced(monkeypatch, voice):
    """The dummy driver plays in real time, so the reserved channel stays busy only while blocks keep coming."""
    pygame = pytest.importorskip("pygame")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    audio = PygameAudio(pygame.mixer)
    try:
        channel = pygame.mixer.Channel(0)
        audio.set_drive(voice, 0.5, 1.0, 0.5)
        assert eventually(channel.get_busy)
        time.sleep(0.3)                        # several blocks later the stream still plays
        assert channel.get_busy()
        audio.play("ready")                    # a one-shot takes another channel
        assert channel.get_busy()
        audio.set_drive(None, 0.0, 0.0, 0.0)
        assert eventually(lambda: not channel.get_busy())
    finally:
        audio.close()
