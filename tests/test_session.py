import csv

import pytest
import serial

from carlink.car_state import Status
from carlink.protocol import encode_control
from carlink.session import DASHBOARD_BUTTON, HORN_BUTTON, Session, button_mask
from helpers import FakePort, status_frame, wait_for
from test_sound import Recorder


@pytest.fixture
def setup(tmp_path):
    audio = Recorder()
    port = FakePort()
    session = Session(audio, "", tmp_path, open_port=lambda device, baud: port)
    yield session, audio, port, tmp_path
    session.close()


def controls(*buttons):
    mask = 0
    for number in buttons:
        mask |= button_mask(number)
    return (32768, 0, 0, mask, 0xFFFF)


def test_button_numbers_are_one_based_bits():
    assert button_mask(1) == 1 and button_mask(6) == 0x20 and button_mask(13) == 0x1000


def test_dashboard_button_toggles_on_press_not_while_held(setup):
    session = setup[0]
    assert not session.show_dashboard
    session.update(controls(DASHBOARD_BUTTON))
    session.update(controls(DASHBOARD_BUTTON))
    assert session.show_dashboard
    session.update(controls())
    session.update(controls(DASHBOARD_BUTTON))
    assert not session.show_dashboard


def test_lost_wheel_sends_neutral_frames_and_shows_wheel_lost(setup):
    session, port = setup[0], setup[2]
    session.connect("COM9", 115200, 0.01)
    session.update((100, 200, 300, 0x20, 4500))
    assert not session.update((100, 200, 300, 0x20, 4500)).wheel_lost
    port.written.clear()
    snapshot = session.update(None)
    assert snapshot.wheel_lost and snapshot.controls == (32768, 0, 0, 0, 0xFFFF)
    assert wait_for(lambda: len(port.written) >= 3)
    assert set(port.written[-3:]) == {encode_control((32768, 0, 0, 0, 0xFFFF))}


def test_wheel_that_stops_refreshing_goes_neutral_after_the_timeout(tmp_path):
    session = Session(Recorder(), "", tmp_path, open_port=lambda device, baud: FakePort(),
                      control_timeout_s=0.1)
    try:
        session.connect("COM9", 115200, 0.01)
        assert not session.update(controls(HORN_BUTTON)).wheel_lost
        assert wait_for(lambda: session.snapshot().wheel_lost, timeout=1.0)
    finally:
        session.close()


def test_lost_wheel_releases_the_horn_and_presses_no_button(setup):
    session, audio = setup[0], setup[1]
    session.update(controls(HORN_BUTTON))
    session.update(None)
    assert audio.calls == [("start", "horn"), ("stop", "horn")]
    session.update(None)
    assert not session.show_dashboard


def test_dashboard_button_held_across_a_wheel_loss_counts_as_a_new_press(setup):
    session = setup[0]
    session.update(controls(DASHBOARD_BUTTON))
    assert session.show_dashboard
    session.update(None)
    session.update(controls(DASHBOARD_BUTTON))
    assert not session.show_dashboard


def test_button_8_is_not_assigned(setup):
    session = setup[0]
    session.update(controls(8))
    assert not session.show_dashboard


def test_horn_follows_button_6(setup):
    session, audio = setup[0], setup[1]
    session.update(controls(HORN_BUTTON))
    session.update(controls(HORN_BUTTON, 3))
    session.update(controls(3))
    assert audio.calls == [("start", "horn"), ("stop", "horn")]


def test_update_hands_the_controls_to_the_link(setup):
    session, port = setup[0], setup[2]
    session.connect("COM9", 115200, 0.01)
    session.update((1, 2, 0, 4, 5))
    session.update((1, 2, 3, 4, 5))
    assert wait_for(lambda: any(frame == encode_control((1, 2, 3, 4, 5)) for frame in list(port.written)))


def test_status_frames_reach_sound_and_the_csv_log(setup):
    session, audio, port, tmp_path = setup
    session.connect("COM9", 115200, 0.01)
    port.incoming += status_frame(seq=1, gear=1, status=0)
    assert wait_for(lambda: session.update(controls()).live_state is not None)
    audio.clear()
    port.incoming += status_frame(seq=2, gear=1, status=int(Status.IGNITION))
    assert wait_for(lambda: session.update(controls()).live_state.seq == 2)
    assert audio.named("play") == ["ignition"]
    session.disconnect()
    files = list(tmp_path.glob("run_*.csv"))
    assert len(files) == 1
    with open(files[0], newline="") as f:
        assert [row[1] for row in csv.reader(f)][1:] == ["1", "2"]


def test_connect_failure_leaves_no_log_and_is_reported(tmp_path):
    def refuse(device, baud):
        raise serial.SerialException("busy")

    session = Session(Recorder(), "", tmp_path, open_port=refuse)
    with pytest.raises(serial.SerialException):
        session.connect("COM9", 115200, 0.02)
    assert not session.snapshot().running
    assert list(tmp_path.iterdir()) == []


def test_no_response_alert_reaches_the_sound_planner(setup):
    session, audio = setup[0], setup[1]
    session.connect("COM9", 115200, 0.01)
    assert wait_for(lambda: session.update(controls()).no_response, timeout=2.5)
    assert audio.named("play") == ["alert"]


def test_silent_audio_reason_is_kept_for_the_ui(tmp_path):
    session = Session(Recorder(), "SDL_AUDIODRIVER=dummy", tmp_path)
    assert session.audio_error == "SDL_AUDIODRIVER=dummy"
