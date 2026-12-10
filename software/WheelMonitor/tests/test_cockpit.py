import csv

import pytest
import serial

from carlink.car_state import Gear, HeadlightMode, Limit, Status
from carlink.cockpit import HORN_BUTTON, INFO_BUTTON, VIEW_BUTTON, Cockpit, button_mask, hint_for
from carlink.protocol import NEUTRAL_CONTROLS, encode_control
from carlink.replay import RunError
from carlink.users import FACE_BYTES, Role
from helpers import FakeClock, FakePort, make_state, status_frame, wait_for
from test_sound import Recorder
from wheel import WheelDevice, WheelInput, WheelReading

ON = Status.IGNITION


class FakeWheel:
    label = "fake"

    def __init__(self):
        self.reading = None
        self.closed = False

    def devices(self):
        return [WheelDevice(1, "T98")]

    def read(self, device_id):
        return self.reading

    def problem(self):
        return ""

    def close(self):
        self.closed = True


def press(*buttons, accel=0):
    mask = 0
    for number in buttons:
        mask |= button_mask(number)
    return WheelReading(0x8000, 0, accel, mask, 0xFFFF)


@pytest.fixture
def setup(tmp_path):
    audio, port, backend = Recorder(), FakePort(), FakeWheel()
    cockpit = Cockpit(WheelInput(backend), audio, "", tmp_path / "settings.json", tmp_path / "logs",
                      open_port=lambda device: port)
    cockpit.set_setting("port", "COM9")
    cockpit.set_setting("interval_ms", 10)
    yield cockpit, audio, port, backend, tmp_path
    cockpit.close()


def test_a_button_press_is_reported_once_per_press(setup):
    cockpit, backend = setup[0], setup[3]
    view = button_mask(VIEW_BUTTON)
    backend.reading = press(VIEW_BUTTON)
    assert cockpit.tick().pressed == view
    assert cockpit.tick().pressed == 0
    backend.reading = press(VIEW_BUTTON, INFO_BUTTON)
    assert cockpit.tick().pressed == button_mask(INFO_BUTTON)
    backend.reading = press()
    cockpit.tick()
    backend.reading = press(VIEW_BUTTON)
    assert cockpit.tick().pressed == view


def test_horn_follows_button_6_and_stops_when_the_wheel_is_lost(setup):
    cockpit, audio, backend = setup[0], setup[1], setup[3]
    sign_in(cockpit)
    backend.reading = press()
    cockpit.tick()
    backend.reading = press(HORN_BUTTON)
    cockpit.tick()
    cockpit.tick()
    backend.reading = None
    cockpit.tick()
    assert [c for c in audio.calls if c[0] in ("start", "stop")] == [("start", "horn"), ("stop", "horn")]


def test_wheel_reading_reaches_the_car(setup):
    cockpit, port, backend = setup[0], setup[2], setup[3]
    sign_in(cockpit)
    cockpit.connect()
    backend.reading = WheelReading(1, 2, 0, 0, 0xFFFF)
    cockpit.tick()
    backend.reading = WheelReading(1, 2, 3, 4, 5)
    cockpit.tick()
    assert wait_for(lambda: encode_control((1, 2, 3, 4, 5)) in list(port.written))


def test_frames_reach_the_view_the_sound_and_the_log(setup):
    cockpit, audio, port, backend, tmp_path = setup
    backend.reading = press()
    cockpit.connect()
    port.incoming += status_frame(seq=1, gear=1, status=0)
    assert wait_for(lambda: cockpit.tick().state is not None)
    audio.clear()
    port.incoming += status_frame(seq=2, gear=1, status=int(ON), detail=0x25)
    assert wait_for(lambda: cockpit.tick().state.seq == 2)
    frame = cockpit.tick()
    assert (frame.state.limit, frame.state.headlight_mode) == (Limit.PARK, HeadlightMode.ON)
    assert audio.named("play")[-2:] == ["ready", "motor_start"]
    cockpit.disconnect()
    files = list((tmp_path / "logs").glob("run_*.csv"))
    with open(files[0], newline="") as f:
        assert [row[1] for row in csv.reader(f)][1:] == ["1", "2"]


def test_no_response_is_a_sounded_warning(setup):
    cockpit, audio = setup[0], setup[1]
    cockpit.connect()
    assert wait_for(lambda: any(a.key == "no_response.other" for a in cockpit.tick().alerts), timeout=2.5)
    assert "alert" in audio.named("play")


def test_connect_needs_a_port_and_a_failed_open_leaves_no_log(tmp_path):
    def refuse(device):
        raise serial.SerialException("busy")

    cockpit = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "s.json", tmp_path / "logs",
                      open_port=refuse)
    with pytest.raises(ValueError):
        cockpit.connect()
    cockpit.set_setting("port", "COM9")
    with pytest.raises(serial.SerialException):
        cockpit.connect()
    assert not cockpit.tick().link.running and not (tmp_path / "logs").exists()
    cockpit.close()


def test_settings_persist_and_apply_volumes(setup):
    cockpit, audio, tmp_path = setup[0], setup[1], setup[4]
    audio.clear()
    cockpit.set_setting("volume", 40)
    assert ("volume", "alert", 0.4) in audio.calls
    reloaded = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "settings.json", tmp_path / "x")
    assert reloaded.settings.volume == 40 and reloaded.settings.port == "COM9"
    reloaded.close()


def test_the_drive_sound_setting_applies_at_once_persists_and_refuses_bad_values(setup):
    cockpit, audio, tmp_path = setup[0], setup[1], setup[4]
    audio.clear()
    cockpit.set_setting("drive_sound", "electric")
    with pytest.raises(ValueError):
        cockpit.set_setting("drive_sound", "diesel")
    assert cockpit.settings.drive_sound == "electric"
    reloaded = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "settings.json", tmp_path / "x")
    assert reloaded.settings.drive_sound == "electric"
    reloaded.close()


def test_the_startup_sound_plays_once_and_follows_the_master_volume(tmp_path):
    audio = Recorder()
    cockpit = Cockpit(WheelInput(FakeWheel()), audio, "", tmp_path / "s.json", tmp_path / "x")
    assert ("volume", "startup", 0.8) in audio.calls
    cockpit.startup_sound()
    cockpit.startup_sound()
    assert audio.named("play") == ["startup"]
    cockpit.close()


def test_a_trip_is_summarised_when_the_ignition_goes_off(setup):
    cockpit, port, backend = setup[0], setup[2], setup[3]
    backend.reading = press()
    cockpit.connect()
    port.incoming += status_frame(seq=1, gear=1, status=int(ON))
    assert wait_for(lambda: cockpit.tick().state is not None)
    port.incoming += status_frame(seq=2, gear=2, status=int(ON), output=20)
    assert wait_for(lambda: cockpit.tick().state.seq == 2)
    assert cockpit.tick().last_trip is None
    port.incoming += status_frame(seq=3, gear=1, status=0)
    assert wait_for(lambda: cockpit.tick().last_trip is not None)
    trip = cockpit.tick().last_trip
    assert trip.shifts == 2 and trip.max_forward_pct == 20


def test_replay_shows_the_logged_run_and_is_refused_while_connected(setup):
    cockpit, port, backend = setup[0], setup[2], setup[3]
    backend.reading = press()
    cockpit.connect()
    for seq in range(1, 4):
        port.incoming += status_frame(seq=seq, gear=0, status=int(ON | Status.REVERSE_LIGHT), rear=10 + seq)
    assert wait_for(lambda: (cockpit.tick().state or make_state(seq=0)).seq == 3)
    assert wait_for(lambda: cockpit.log_path is not None)  # the link thread logs after it publishes
    path = cockpit.log_path
    with pytest.raises(RuntimeError):
        cockpit.open_run(path)
    cockpit.disconnect()
    run = cockpit.open_run(path)
    assert len(run.samples) == 3
    frame = cockpit.tick()
    first = max(s.state.seq for s in run.samples if s.t == 0.0)  # rows stamped in the same millisecond
    assert not frame.live and frame.state.seq == first and frame.replay.name == path.name
    assert [a.key for a in frame.alerts] == ["rear_stop"]
    cockpit.seek(run.duration_s)
    assert cockpit.tick().state.seq == 3
    cockpit.close_run()
    assert cockpit.tick().live


def test_bad_run_files_are_refused(setup):
    cockpit, tmp_path = setup[0], setup[4]
    bad = tmp_path / "run_bad.csv"
    bad.write_text("x\n")
    with pytest.raises(RunError):
        cockpit.open_run(bad)
    assert cockpit.tick().live


@pytest.mark.parametrize("state, accel, key", [
    (make_state(gear=Gear.P), 0, "hint_start"),
    (make_state(gear=Gear.P, status=ON, limit=Limit.PARK), 100, "hint_select_gear"),
    (make_state(gear=Gear.P, status=ON, limit=Limit.PARK), 0, ""),
    (make_state(gear=Gear.FIRST, status=ON, limit=Limit.THROTTLE_HELD), 100, "hint_release_accel"),
    (make_state(gear=Gear.FIRST, status=ON | Status.TIME_WARNING | Status.TIME_STOP, limit=Limit.TIME_STOP), 0,
     "hint_time_stop"),
    (make_state(gear=Gear.FIRST, status=ON, limit=Limit.POT), 0, "hint_pot"),
    (make_state(gear=Gear.FIRST, status=ON, limit=Limit.GEAR), 0, ""),
    (None, 0, ""),
])
def test_hints(state, accel, key):
    assert hint_for(state, (0x8000, 0, accel, 0, 0xFFFF)) == key


# ---------- user accounts and the drive permission ----------

def sign_in(cockpit, name="Ada", role="admin", pin="1234"):
    """The first user signs in by being created; later ones need an admin signed in."""
    return cockpit.add_user(name, role, 0, pin)


def sent(port):
    return list(port.written)


def test_a_guest_cannot_move_the_car(setup):
    cockpit, port, backend = setup[0], setup[2], setup[3]
    cockpit.connect()
    cockpit.sign_in_guest()
    backend.reading = WheelReading(1, 2, 0, 4, 5)
    cockpit.tick()
    backend.reading = WheelReading(1, 2, 3, 4, 5)
    frame = cockpit.tick()
    assert frame.controls == NEUTRAL_CONTROLS and frame.guest and not frame.may_drive and frame.user is None
    assert wait_for(lambda: encode_control(NEUTRAL_CONTROLS) in sent(port))
    assert encode_control((1, 2, 3, 4, 5)) not in sent(port)


def test_nobody_signed_in_cannot_move_the_car(setup):
    cockpit, backend = setup[0], setup[3]
    cockpit.connect()
    backend.reading = WheelReading(1, 2, 3, 4, 5)
    frame = cockpit.tick()
    assert frame.controls == NEUTRAL_CONTROLS and not frame.guest and not frame.may_drive


def test_signing_in_with_the_pin_lets_the_wheel_through_and_signing_out_stops_it(setup):
    cockpit, port, backend = setup[0], setup[2], setup[3]
    ada = sign_in(cockpit)
    cockpit.sign_out()
    cockpit.connect()
    backend.reading = WheelReading(1, 2, 3, 4, 5)
    assert cockpit.tick().controls == NEUTRAL_CONTROLS
    assert not cockpit.sign_in_pin(ada.id, "0000").ok
    assert cockpit.tick().controls == NEUTRAL_CONTROLS
    assert cockpit.sign_in_pin(ada.id, "1234").ok
    backend.reading = WheelReading(1, 2, 0, 0, 0xFFFF)   # every input reads released first
    cockpit.tick()
    backend.reading = WheelReading(1, 2, 3, 4, 5)
    frame = cockpit.tick()
    assert frame.controls == (1, 2, 3, 4, 5) and frame.may_drive
    assert (frame.user.id, frame.user.name, frame.user.role) == (ada.id, "Ada", "admin")
    assert wait_for(lambda: encode_control((1, 2, 3, 4, 5)) in sent(port))
    cockpit.sign_out()
    frame = cockpit.tick()
    assert frame.controls == NEUTRAL_CONTROLS and frame.user is None and not frame.guest
    assert frame.link.running   # signing out does not disconnect


def test_a_pedal_held_while_signing_in_does_not_move_the_car(setup):
    cockpit, backend = setup[0], setup[3]
    ada = sign_in(cockpit)
    cockpit.sign_out()
    cockpit.connect()
    backend.reading = WheelReading(1, 2, 3, 4, 5)
    cockpit.tick()
    cockpit.sign_in_pin(ada.id, "1234")
    assert cockpit.tick().controls == (1, 2, 0, 0, 0xFFFF)
    backend.reading = WheelReading(1, 2, 0, 0, 0xFFFF)
    cockpit.tick()
    backend.reading = WheelReading(1, 2, 3, 4, 5)
    assert cockpit.tick().controls == (1, 2, 3, 4, 5)


def test_a_paddle_held_while_confirming_the_pin_does_not_shift_the_car(setup):
    cockpit, backend = setup[0], setup[3]
    ada = sign_in(cockpit)
    cockpit.sign_out()
    cockpit.connect()
    backend.reading = WheelReading(1, 2, 0, 0b10, 9000)   # right paddle and a d-pad direction held
    cockpit.tick()
    cockpit.sign_in_pin(ada.id, "1234")
    assert cockpit.tick().controls == (1, 2, 0, 0, 0xFFFF)
    backend.reading = WheelReading(1, 2, 0, 0, 0xFFFF)
    cockpit.tick()
    backend.reading = WheelReading(1, 2, 0, 0b10, 9000)
    assert cockpit.tick().controls == (1, 2, 0, 0b10, 9000)


def test_the_horn_is_silent_for_a_guest_and_sounds_for_a_driver(setup):
    cockpit, audio, backend = setup[0], setup[1], setup[3]
    cockpit.sign_in_guest()
    backend.reading = press(HORN_BUTTON)
    cockpit.tick()
    cockpit.tick()
    assert [c for c in audio.calls if c == ("start", "horn")] == []
    sign_in(cockpit)
    cockpit.tick()
    assert [c for c in audio.calls if c == ("start", "horn")] == []   # held across the sign-in: masked
    backend.reading = press()
    cockpit.tick()
    backend.reading = press(HORN_BUTTON)
    cockpit.tick()
    assert [c for c in audio.calls if c == ("start", "horn")] == [("start", "horn")]


def test_the_view_button_works_for_a_guest(setup):
    cockpit, backend = setup[0], setup[3]
    cockpit.sign_in_guest()
    backend.reading = press(VIEW_BUTTON)
    assert cockpit.tick().pressed == button_mask(VIEW_BUTTON)


def test_the_sign_in_hint_shows_while_connected_and_unable_to_drive(setup):
    cockpit, backend = setup[0], setup[3]
    backend.reading = press()
    assert cockpit.tick().hint == ""                      # no link: nothing to sign in for
    cockpit.connect()
    assert cockpit.tick().hint == "hint_sign_in"
    cockpit.sign_in_guest()
    assert cockpit.tick().hint == "hint_sign_in"
    sign_in(cockpit)
    assert cockpit.tick().hint == ""


def test_the_first_user_becomes_an_admin_and_is_signed_in(setup):
    cockpit = setup[0]
    assert cockpit.first_run and not cockpit.may_drive
    ada = cockpit.add_user("Ada", "driver", 1, "1234")
    assert ada.role is Role.ADMIN and not cockpit.first_run
    assert cockpit.user == ada and cockpit.may_drive and not cockpit.guest
    cockpit.sign_out()
    with pytest.raises(PermissionError):
        cockpit.add_user("Bo", "driver", 1, "1234")


def test_users_are_saved_next_to_the_settings_and_reloaded(setup):
    cockpit, tmp_path = setup[0], setup[4]
    ada = sign_in(cockpit)
    assert (tmp_path / "users.json").exists() and cockpit.users_error == ""
    reloaded = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "settings.json", tmp_path / "x")
    assert reloaded.users == (ada,) and reloaded.users_problems == [] and not reloaded.may_drive
    reloaded.close()


def test_users_path_can_be_given_and_a_failed_save_is_reported(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    cockpit = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "s.json", tmp_path / "x",
                      users_path=blocker / "users.json")
    cockpit.add_user("Ada", "admin", 0, "1234")
    assert cockpit.users_error != "" and cockpit.may_drive   # the account works for this session
    cockpit.close()


def test_a_corrupt_users_file_is_reported_and_kept(tmp_path):
    (tmp_path / "users.json").write_text("garbage")
    cockpit = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "s.json", tmp_path / "x")
    assert len(cockpit.users_problems) == 1 and cockpit.first_run
    cockpit.add_user("Ada", "admin", 0, "1234")
    assert "users.json" in cockpit.users_error
    assert (tmp_path / "users.json").read_text() == "garbage"
    cockpit.close()


@pytest.fixture
def accounts(setup):
    cockpit = setup[0]
    ada = sign_in(cockpit)
    bo = cockpit.add_user("Bo", "driver", 2, "2222")
    cy = cockpit.add_user("Cy", "driver", 3, "3333")
    return cockpit, ada, bo, cy


def test_a_driver_cannot_manage_other_accounts(accounts):
    cockpit, ada, bo, cy = accounts
    cockpit.sign_out()
    assert cockpit.sign_in_pin(bo.id, "2222").ok
    for call in (lambda: cockpit.remove_user(cy.id), lambda: cockpit.add_user("Di", "driver", 0, "1234"),
                 lambda: cockpit.set_role(cy.id, Role.ADMIN), lambda: cockpit.set_role(bo.id, Role.ADMIN),
                 lambda: cockpit.set_pin(cy.id, "9999"), lambda: cockpit.rename(cy.id, "Zed"),
                 lambda: cockpit.set_faces(cy.id, []), lambda: cockpit.remove_user("unknown"),
                 cockpit.remove_all_users):
        with pytest.raises(PermissionError):
            call()
    assert [u.name for u in cockpit.users] == ["Ada", "Bo", "Cy"]


def test_a_driver_may_change_their_own_pin_name_and_faces(accounts):
    cockpit, ada, bo, cy = accounts
    cockpit.sign_out()
    cockpit.sign_in_pin(bo.id, "2222")
    cockpit.set_pin(bo.id, "5555")
    cockpit.rename(bo.id, "Bob")
    assert cockpit.set_faces(bo.id, [bytes(FACE_BYTES)]).faces == (bytes(FACE_BYTES),)
    assert cockpit.user.name == "Bob"
    cockpit.sign_out()
    assert cockpit.sign_in_pin(bo.id, "5555").ok


def test_guests_cannot_manage_accounts(accounts):
    cockpit, ada, bo, cy = accounts
    cockpit.sign_in_guest()
    with pytest.raises(PermissionError):
        cockpit.rename(bo.id, "Zed")
    with pytest.raises(PermissionError):
        cockpit.add_user("Di", "driver", 0, "1234")


def test_an_admin_manages_accounts_but_not_their_own_removal(accounts, setup):
    cockpit, ada, bo, cy = accounts
    tmp_path = setup[4]
    cockpit.set_role(bo.id, Role.ADMIN)
    cockpit.set_pin(cy.id, "9999")
    cockpit.rename(cy.id, "Cyd")
    cockpit.remove_user(cy.id)
    with pytest.raises(PermissionError):
        cockpit.remove_user(ada.id)
    with pytest.raises(ValueError):
        cockpit.remove_user("unknown")
    reloaded = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "settings.json", tmp_path / "x")
    assert [u.name for u in reloaded.users] == ["Ada", "Bo"] and reloaded.users[1].role is Role.ADMIN
    reloaded.close()


def test_an_admin_removes_every_account_and_the_program_starts_over(accounts, setup):
    cockpit, ada, bo, cy = accounts
    audio, tmp_path = setup[1], setup[4]
    cockpit.set_faces(bo.id, [bytes(FACE_BYTES)])
    cockpit.remove_all_users()
    assert cockpit.users == () and cockpit.first_run and cockpit.user is None and not cockpit.guest
    assert audio.named("play")[-1] == "goodbye" and cockpit.users_error == ""
    reloaded = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "settings.json", tmp_path / "x")
    assert reloaded.first_run
    reloaded.close()
    first = cockpit.add_user("Di", "driver", 0, "1234")
    assert first.role is Role.ADMIN and cockpit.user.id == first.id


def test_the_last_admin_rules_reach_the_cockpit(setup):
    cockpit = setup[0]
    ada = sign_in(cockpit)
    with pytest.raises(PermissionError):
        cockpit.set_role(ada.id, Role.DRIVER)


def test_face_sign_in_needs_a_known_user(accounts, setup):
    cockpit, ada, bo, cy = accounts
    cockpit.sign_out()
    with pytest.raises(ValueError):
        cockpit.sign_in_face("unknown")
    assert not cockpit.may_drive
    cockpit.sign_in_face(bo.id)
    assert cockpit.user == bo and cockpit.may_drive


def test_a_locked_pin_entry_refuses_the_right_pin_until_the_clock_passes(tmp_path):
    clock = FakeClock(50.0)
    cockpit = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "s.json", tmp_path / "x", clock=clock)
    ada = sign_in(cockpit)
    cockpit.sign_out()
    for _ in range(5):
        result = cockpit.sign_in_pin(ada.id, "0000")
    assert result.locked_for_s == 30.0 and result.attempts_left == 0
    assert not cockpit.sign_in_pin(ada.id, "1234").ok and not cockpit.may_drive
    clock.advance(30.0)
    assert cockpit.sign_in_pin(ada.id, "1234").ok
    cockpit.close()


# ---------- session cues: an app sound, and the car's melody when it answers ----------

def cue_frames(port):
    """(cue, name) of every cue frame written, in order."""
    found = []
    for packet in port.written:
        at = packet.find(b"\xAA\x56")
        if at >= 0:
            frame = packet[at:at + 14]
            found.append((frame[2] & 0x0F, frame[3:11].rstrip(b"\0").decode()))
    return found


def answering(cockpit, port, backend):
    backend.reading = press()
    cockpit.connect()
    port.incoming += status_frame(seq=1)
    assert wait_for(lambda: cockpit.tick().state is not None)


def test_a_driver_signing_in_hears_welcome_and_the_car_greets_them_by_name(setup):
    from carlink.protocol import Cue
    cockpit, audio, port, backend = setup[0], setup[1], setup[2], setup[3]
    answering(cockpit, port, backend)
    audio.clear()
    sign_in(cockpit, name="Minji")
    assert audio.named("play") == ["welcome"]
    assert wait_for(lambda: cue_frames(port)[-1:] == [(Cue.WELCOME, "MINJI")])


def test_wrong_pin_guest_lockout_and_sign_out_each_have_their_cue(setup):
    from carlink.protocol import Cue
    from carlink.users import MAX_PIN_FAILURES
    cockpit, audio, port, backend = setup[0], setup[1], setup[2], setup[3]
    ada = sign_in(cockpit)
    answering(cockpit, port, backend)
    cockpit.sign_out()
    assert wait_for(lambda: (Cue.GOODBYE, "ADA") in cue_frames(port))
    for _ in range(MAX_PIN_FAILURES):
        cockpit.sign_in_pin(ada.id, "0000")
    assert wait_for(lambda: cue_frames(port)[-1:] == [(Cue.LOCKED, "ADA")])
    cockpit.sign_in_guest()
    assert wait_for(lambda: cue_frames(port)[-1:] == [(Cue.DENIED, "GUEST")])
    assert audio.named("play")[-MAX_PIN_FAILURES - 2:] == (
        ["goodbye"] + ["denied"] * (MAX_PIN_FAILURES - 1) + ["locked", "denied"])


def test_signing_out_twice_says_goodbye_once(setup):
    cockpit, audio = setup[0], setup[1]
    sign_in(cockpit)
    cockpit.sign_out()
    cockpit.sign_out()
    assert audio.named("play").count("goodbye") == 1


def test_a_car_that_is_not_answering_gets_no_cue_and_hears_the_session_when_it_appears(setup):
    from carlink.protocol import Cue
    cockpit, audio, port, backend = setup[0], setup[1], setup[2], setup[3]
    sign_in(cockpit, name="Ada")
    assert audio.named("play") == ["welcome"]
    backend.reading = press()
    cockpit.connect()
    cockpit.tick()
    assert cue_frames(port) == []
    port.incoming += status_frame(seq=1)
    assert wait_for(lambda: cockpit.tick().state is not None)
    assert audio.named("play") == ["welcome", "welcome"]
    assert wait_for(lambda: cue_frames(port)[-1:] == [(Cue.WELCOME, "ADA")])


def test_a_recognised_face_at_the_car_is_greeted_and_a_rejected_one_denied(setup):
    cockpit, audio = setup[0], setup[1]
    ada = sign_in(cockpit)
    audio.clear()
    cockpit.greet(ada.id)
    cockpit.face_rejected()
    assert audio.named("play") == ["greet", "denied"]
    with pytest.raises(ValueError):
        cockpit.greet("nobody")


# ---------- leaving the session, and who may configure ----------

def report(cockpit, port, seq, gear, status):
    port.incoming += status_frame(seq=seq, gear=int(gear), status=int(status))
    assert wait_for(lambda: (cockpit.tick().state or make_state(seq=0)).seq == seq)


def test_the_session_cannot_be_left_while_the_car_is_driving(accounts, setup):
    cockpit, ada, bo, cy = accounts
    port, backend = setup[2], setup[3]
    backend.reading = press()
    cockpit.connect()
    report(cockpit, port, 1, Gear.SECOND, ON)
    assert cockpit.change_user_blocker == "gear"
    for leave in (cockpit.sign_out, cockpit.sign_in_guest, cockpit.remove_all_users):
        with pytest.raises(PermissionError):
            leave()
    assert cockpit.user.id == ada.id and len(cockpit.users) == 3
    report(cockpit, port, 2, Gear.P, ON)
    assert cockpit.change_user_blocker == ""
    cockpit.sign_out()
    assert cockpit.user is None


@pytest.mark.parametrize("scene", ["ignition off", "not connected", "not answering"])
def test_leaving_the_session_is_allowed_unless_the_car_is_driving(accounts, setup, scene):
    cockpit, ada, bo, cy = accounts
    port, backend = setup[2], setup[3]
    backend.reading = press()
    if scene != "not connected":
        cockpit.connect()
    if scene == "ignition off":
        report(cockpit, port, 1, Gear.SECOND, Status(0))
    assert cockpit.change_user_blocker == ""
    cockpit.sign_in_guest()
    assert cockpit.guest


def test_a_signed_out_laptop_can_sign_in_whatever_the_car_does(accounts, setup):
    cockpit, ada, bo, cy = accounts
    port, backend = setup[2], setup[3]
    cockpit.sign_out()
    backend.reading = press()
    cockpit.connect()
    report(cockpit, port, 1, Gear.SECOND, ON)
    assert cockpit.sign_in_pin(bo.id, "2222").ok


ADMIN_ONLY = [("port", "COM3"), ("interval_ms", 30), ("wheel", "x"), ("camera", True),
              ("camera_host", "10.0.0.9"), ("camera_greeting", False)]
PERSONAL = [("language", "en"), ("theme", "light"), ("volume", 20), ("drive_volume", 20), ("touch_sounds", False),
            ("fullscreen", True)]


@pytest.mark.parametrize("name, value", ADMIN_ONLY)
def test_configuration_settings_are_admin_only(accounts, name, value):
    cockpit, ada, bo, cy = accounts
    before = cockpit.settings
    cockpit.sign_out()
    for enter in (lambda: None, lambda: cockpit.sign_in_pin(bo.id, "2222"), cockpit.sign_out, cockpit.sign_in_guest):
        enter()
        with pytest.raises(PermissionError):
            cockpit.set_setting(name, value)
        assert cockpit.settings == before
    cockpit.sign_in_pin(ada.id, "1234")
    cockpit.set_setting(name, value)
    assert getattr(cockpit.settings, name) == value


@pytest.mark.parametrize("name, value", PERSONAL)
def test_personal_settings_are_open_to_everyone(accounts, name, value):
    cockpit, ada, bo, cy = accounts
    cockpit.sign_out()
    cockpit.sign_in_guest()
    cockpit.set_setting(name, value)
    assert getattr(cockpit.settings, name) == value


def test_joining_the_camera_network_is_admin_only(accounts):
    cockpit, ada, bo, cy = accounts
    cockpit.sign_out()
    cockpit.sign_in_guest()
    with pytest.raises(PermissionError):
        cockpit.join_camera_wifi()


def test_connecting_and_disconnecting_the_configured_port_is_open_to_everyone(accounts, setup):
    cockpit, ada, bo, cy = accounts
    cockpit.sign_out()
    cockpit.sign_in_guest()
    cockpit.connect()
    assert cockpit.tick().link.running
    cockpit.disconnect()
    assert not cockpit.tick().link.running


def test_an_admin_chooses_where_the_next_runs_are_recorded_and_can_go_back_to_the_default(setup):
    cockpit, port, tmp_path = setup[0], setup[2], setup[4]
    sign_in(cockpit)
    chosen = tmp_path / "drive" / "runs"
    cockpit.choose_log_folder(str(chosen))
    assert cockpit.log_dir == chosen and chosen.is_dir()
    reloaded = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "settings.json", tmp_path / "logs")
    assert reloaded.log_dir == chosen
    reloaded.close()
    cockpit.connect()
    port.incoming += status_frame(seq=1, gear=1, status=0)
    assert wait_for(lambda: cockpit.tick().state is not None)
    cockpit.disconnect()
    assert len(list(chosen.glob("run_*.csv"))) == 1 and not list((tmp_path / "logs").glob("run_*.csv"))
    cockpit.choose_log_folder("")
    assert cockpit.log_dir == tmp_path / "logs"


def test_a_folder_that_cannot_be_written_is_refused_and_only_an_admin_may_choose(setup):
    cockpit, tmp_path = setup[0], setup[4]
    sign_in(cockpit)
    blocker = tmp_path / "a_file"
    blocker.write_text("")
    with pytest.raises(OSError):
        cockpit.choose_log_folder(str(blocker / "runs"))
    assert cockpit.log_dir == tmp_path / "logs"
    cockpit.sign_out()
    with pytest.raises(PermissionError):
        cockpit.choose_log_folder(str(tmp_path / "elsewhere"))
    assert not (tmp_path / "elsewhere").exists()
