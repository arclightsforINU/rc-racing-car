"""What the cockpit tells about faults: the frame's fault key (worded for the port kind), restarts and
the wheel speed verdict, driven byte by byte through the real Link without its thread."""
import errno

import pytest
import serial

from carlink.car_state import Gear, Limit, Status
from carlink.cockpit import Cockpit
from carlink.speed_watch import NOISE_AFTER_S, STUCK_AFTER_S
from helpers import FakeClock, FakePort, status_frame
from test_cockpit import FakeWheel
from test_sound import Recorder
from wheel import WheelInput

BANNER = b"#RC-CAR 2026.12.07.1 front=1 speed=1\r\n"
DETAIL = 0x80 | 0x40 | Limit.GEAR      # wheel speed sensor and front sonar fitted


class Rig:
    def __init__(self, tmp_path, kind="bluetooth"):
        self.clock, self.port = FakeClock(), FakePort()
        self.cockpit = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "settings.json", tmp_path / "logs",
                               open_port=lambda device: self.port, clock=self.clock,
                               users_path=tmp_path / "users.json")
        self.cockpit.set_setting("port", "COM9")
        self.cockpit.know_ports({"COM9": kind})
        self.cockpit._link._begin("COM9", 0.02)
        self.seq = 0

    def step(self, data=b"", dt=0.05):
        self.port.incoming += data
        self.cockpit._link._step()
        self.clock.advance(dt)
        return self.cockpit.tick()

    def frame(self, **fields):
        self.seq = (self.seq + 1) % 256
        return status_frame(seq=self.seq, detail=int(DETAIL), **fields)

    def close(self):
        self.cockpit.close()


@pytest.fixture
def rig(tmp_path):
    rig = Rig(tmp_path)
    yield rig
    rig.close()


def keys(frame):
    return [a.key for a in frame.alerts]


def test_a_silent_car_is_worded_for_the_port_kind(rig):
    frames = [rig.step() for _ in range(12)]
    assert frames[-1].fault == "no_response.bluetooth" and "no_response.bluetooth" in keys(frames[-1])
    assert frames[-1].port_kind == "bluetooth"


def test_bytes_that_are_not_frames_are_told_from_silence(rig):
    junk = bytes(range(1, 31))
    frames = [rig.step(junk) for _ in range(12)]
    assert frames[-1].fault == "noise.bluetooth" and "noise.bluetooth" in keys(frames[-1])


def test_a_port_that_vanished_keeps_the_kind_it_was_listed_with(rig):
    rig.cockpit.know_ports({})
    assert [rig.step().port_kind for _ in range(1)] == ["bluetooth"]


def test_a_port_never_listed_gets_its_kind_from_its_name(tmp_path):
    rig = Rig(tmp_path, kind="")
    try:
        rig.cockpit.set_setting("port", "/dev/cu.HC-06")
        rig.cockpit._link._begin("/dev/cu.HC-06", 0.02)
        assert rig.step().port_kind == "bluetooth"
    finally:
        rig.close()


def test_status_frames_without_controls_reaching_the_car_become_a_link_fault_after_two_seconds(rig):
    for _ in range(50):
        frame = rig.step(rig.frame(status=int(Status.SIGNAL_LOST)))
    assert frame.fault == "signal_lost.bluetooth"
    assert "signal_lost.bluetooth" in keys(frame)


def test_a_car_restart_is_a_caution_alert_that_lapses(rig):
    rig.step(rig.frame() + BANNER)
    for _ in range(100):
        rig.step(rig.frame())
    rig.seq = -1
    frame = rig.step(rig.frame() + BANNER)
    for _ in range(3):
        frame = rig.step(rig.frame())
    assert frame.link.car_restarts == 1 and "car_restarted" in keys(frame)
    for _ in range(int(16 / 0.05)):
        frame = rig.step(rig.frame())
    assert "car_restarted" not in keys(frame) and frame.link.car_restarts == 1


def test_a_wheel_that_does_not_turn_under_output_is_reported_after_a_few_seconds(rig):
    state = dict(gear=int(Gear.FIRST), status=int(Status.IGNITION), output=30, speed=0)
    for _ in range(int(STUCK_AFTER_S / 0.05) - 3):
        frame = rig.step(rig.frame(**state))
    assert frame.speed_fault == ""
    for _ in range(8):
        frame = rig.step(rig.frame(**state))
    assert frame.speed_fault == "speed_stuck" and "speed_stuck" in keys(frame)


def test_a_speed_with_no_output_is_noise_after_a_few_seconds(rig):
    state = dict(gear=int(Gear.P), status=0, output=0, speed=15)
    for _ in range(int(NOISE_AFTER_S / 0.05) + 5):
        frame = rig.step(rig.frame(**state))
    assert frame.speed_fault == "speed_noise" and "speed_noise" in keys(frame)


def test_a_failed_first_connect_is_a_port_fault_in_the_frame(tmp_path):
    def refuse(device):
        raise serial.SerialException(errno.ENOENT, "could not open port: No such file or directory")

    cockpit = Cockpit(WheelInput(FakeWheel()), Recorder(), "", tmp_path / "s.json", tmp_path / "logs",
                      open_port=refuse, users_path=tmp_path / "users.json")
    try:
        cockpit.set_setting("port", "COM9")
        cockpit.know_ports({"COM9": "bluetooth"})
        with pytest.raises(serial.SerialException):
            cockpit.connect()
        frame = cockpit.tick()
        assert not frame.link.running and frame.fault == "port_gone.bluetooth"
        assert "port_gone.bluetooth" not in keys(frame)      # a button press that failed is a toast, not an alarm
    finally:
        cockpit.close()
