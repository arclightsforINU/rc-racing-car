import errno
import time

import pytest
import serial

from carlink import link as link_module
from carlink.car_state import Status
from carlink.link import BOOT_SEQ_FRAMES, Link, open_failure_cause
from carlink.protocol import NEUTRAL_CONTROLS, encode_control
from helpers import FakeClock, FakePort, status_frame, wait_for


class Ports:
    """Hands out FakePorts; `fail` makes the next opens raise."""

    def __init__(self):
        self.opened = []
        self.fail = None

    def __call__(self, device):
        if self.fail:
            raise self.fail
        port = FakePort()
        self.opened.append((device, port))
        return port

    @property
    def current(self):
        return self.opened[-1][1]


@pytest.fixture
def ports():
    return Ports()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def link(ports, clock):
    link = Link(open_port=ports, clock=clock)
    link._begin("COM9", 0.02)
    return link


def test_each_step_sends_the_latest_controls(link, ports):
    link.send(NEUTRAL_CONTROLS)
    link.send((1, 2, 3, 4, 5))
    link._step()
    link.send((6, 7, 8, 9, 10))
    link._step()
    assert ports.current.written == [encode_control((1, 2, 3, 4, 5)), encode_control((6, 7, 8, 9, 10))]
    assert link.snapshot().tx_bytes == 28


def test_sends_neutral_frames_before_the_first_wheel_reading(link, ports):
    link._step()
    assert ports.current.written == [encode_control((32768, 0, 0, 0, 0xFFFF))]
    assert NEUTRAL_CONTROLS == (32768, 0, 0, 0, 0xFFFF)
    assert link.snapshot().wheel_lost


def test_stale_controls_are_replaced_by_neutral_frames_that_keep_flowing(link, ports, clock):
    link.send(NEUTRAL_CONTROLS)
    link.send((100, 200, 300, 0x20, 4500))
    link._step()
    assert not link.snapshot().wheel_lost
    clock.advance(0.29)
    link._step()
    assert ports.current.written[-1] == encode_control((100, 200, 300, 0x20, 4500))
    clock.advance(0.02)
    link._step()
    clock.advance(0.02)
    link._step()
    snapshot = link.snapshot()
    assert ports.current.written[-2:] == [encode_control(NEUTRAL_CONTROLS)] * 2
    assert snapshot.wheel_lost and snapshot.controls == NEUTRAL_CONTROLS
    assert len(ports.current.written) == 4


@pytest.mark.parametrize("lose", ["drop", "stale"])
def test_a_returning_wheel_holds_the_accel_released_until_the_pedal_is(link, ports, clock, lose):
    link.send((100, 200, 0, 0, 0xFFFF))
    link.send((100, 200, 300, 0x20, 4500))
    link._step()
    assert ports.current.written[-1] == encode_control((100, 200, 300, 0x20, 4500))
    if lose == "drop":
        link.drop_controls()
    else:
        clock.advance(1.0)
    link._step()
    link.send((7, 8, 9, 0, 0xFFFF))
    link._step()
    assert ports.current.written[-1] == encode_control((7, 8, 0, 0, 0xFFFF))
    assert not link.snapshot().wheel_lost
    link.send((7, 8, 0, 0, 0xFFFF))
    link.send((7, 8, 9, 0, 0xFFFF))
    link._step()
    assert ports.current.written[-1] == encode_control((7, 8, 9, 0, 0xFFFF))


@pytest.mark.parametrize("lose", ["drop", "stale"])
def test_a_button_or_dpad_held_across_a_gap_is_masked_until_it_is_released(link, ports, clock, lose):
    link.send((1, 2, 0, 0, 0xFFFF))
    if lose == "drop":
        link.drop_controls()
    else:
        clock.advance(1.0)
    link._step()
    link.send((1, 2, 0, 0b0110, 9000))
    link._step()
    assert ports.current.written[-1] == encode_control((1, 2, 0, 0, 0xFFFF))
    link.send((1, 2, 0, 0b0100, 9000))   # one button released, the other still held
    link._step()
    assert ports.current.written[-1] == encode_control((1, 2, 0, 0, 0xFFFF))
    link.send((1, 2, 0, 0b0010, 0xFFFF))   # the d-pad centred, a button released and pressed again
    link._step()
    assert ports.current.written[-1] == encode_control((1, 2, 0, 0b0010, 0xFFFF))
    link.send((1, 2, 0, 0b0010, 4500))   # a fresh d-pad direction is a new press
    link._step()
    assert ports.current.written[-1] == encode_control((1, 2, 0, 0b0010, 4500))


def test_the_brake_and_steering_are_never_held_back(link, ports):
    link.send((100, 200, 0, 0, 0xFFFF))
    link.drop_controls()
    link.send((100, 200, 0, 0, 0xFFFF))
    link._step()
    assert ports.current.written[-1] == encode_control((100, 200, 0, 0, 0xFFFF))


def test_the_first_wheel_reading_also_needs_the_pedal_released(link, ports):
    link.send((7, 8, 9, 0, 0xFFFF))
    link._step()
    assert ports.current.written[-1] == encode_control((7, 8, 0, 0, 0xFFFF))


def test_dropping_the_wheel_sends_neutral_at_once(link, ports):
    link.send((100, 200, 300, 0x20, 4500))
    link.drop_controls()
    link._step()
    assert ports.current.written == [encode_control(NEUTRAL_CONTROLS)]
    assert link.snapshot().wheel_lost


def test_controls_timeout_is_configurable(ports, clock):
    link = Link(open_port=ports, clock=clock, control_timeout_s=1.0)
    link._begin("COM9", 0.02)
    link.send(NEUTRAL_CONTROLS)
    link.send((1, 2, 3, 4, 5))
    clock.advance(0.9)
    link._step()
    assert ports.current.written[-1] == encode_control((1, 2, 3, 4, 5))
    clock.advance(0.2)
    link._step()
    assert ports.current.written[-1] == encode_control(NEUTRAL_CONTROLS)


def test_write_timeout_skips_the_tick_and_keeps_the_connection(link, ports):
    port = ports.current
    port.write_error = serial.SerialTimeoutException("write timeout")
    link._step()
    snapshot = link.snapshot()
    assert snapshot.connected and snapshot.error == "" and snapshot.tx_bytes == 0
    port.write_error = None
    link._step()
    assert len(port.written) == 1 and not port.closed


def test_port_error_closes_and_retries_every_second(link, ports, clock):
    first = ports.current
    first.write_error = serial.SerialException("device lost")
    link._step()
    snapshot = link.snapshot()
    assert first.closed and not snapshot.connected and "device lost" in snapshot.error
    assert snapshot.running

    ports.fail = serial.SerialException("still gone")
    clock.advance(1.0 - 0.01)
    link._step()
    assert len(ports.opened) == 1

    clock.advance(0.02)
    link._step()
    assert "still gone" in link.snapshot().error
    ports.fail = None
    clock.advance(1.0 - 0.01)
    link._step()
    assert len(ports.opened) == 1

    clock.advance(0.02)
    link._step()
    snapshot = link.snapshot()
    assert len(ports.opened) == 2 and snapshot.connected and snapshot.error == ""
    assert ports.current.written


def test_read_error_is_handled_like_a_write_error(link, ports):
    ports.current.read_error = OSError("unplugged")
    link._step()
    assert not link.snapshot().connected


def test_status_frames_update_state_and_receive_time(link, ports, clock):
    ports.current.incoming += status_frame(seq=3, gear=2)
    clock.advance(0.05)
    link._step()
    snapshot = link.snapshot()
    assert snapshot.state.seq == 3 and snapshot.received_at == clock.now
    assert snapshot.rx_bytes == 24


def test_reads_everything_buffered_even_if_the_driver_under_reports_in_waiting(ports):
    class UnderReporting(FakePort):
        @property
        def in_waiting(self):
            return min(1, len(self.incoming))

    port = UnderReporting()
    link = Link(open_port=lambda device: port, clock=FakeClock())
    link._begin("socket://x", 0.02)
    port.incoming += b"".join(status_frame(seq=n) for n in range(10))
    link._step()
    assert link.snapshot().state.seq == 9


def test_echoes_and_garbage_are_not_status(link, ports):
    ports.current.incoming += encode_control((1, 2, 3, 4, 5)) + b"\x00\xA5\x5A\x01"
    link._step()
    snapshot = link.snapshot()
    assert snapshot.state is None and snapshot.rx_bytes > 0


def test_no_response_after_half_a_second_without_valid_status(link, ports, clock):
    ports.current.incoming += status_frame(seq=1)
    link._step()
    assert not link.snapshot().no_response
    clock.advance(0.5 - 0.01)
    assert not link.snapshot().no_response
    clock.advance(0.02)
    snapshot = link.snapshot()
    assert snapshot.no_response and snapshot.live_state is None and snapshot.state is not None


def test_garbage_does_not_reset_the_no_response_timer(link, ports, clock):
    ports.current.incoming += status_frame(seq=1)
    link._step()
    clock.advance(0.4)
    ports.current.incoming += b"\x01\x02\x03"
    link._step()
    clock.advance(0.2)
    assert link.snapshot().no_response


def test_fresh_frame_clears_no_response(link, ports, clock):
    clock.advance(0.6)
    assert link.snapshot().no_response
    ports.current.incoming += status_frame(seq=2)
    link._step()
    snapshot = link.snapshot()
    assert not snapshot.no_response and snapshot.live_state.seq == 2


def test_no_frame_since_connect_counts_from_connect_time(link, clock):
    clock.advance(0.5 - 0.01)
    assert not link.snapshot().no_response
    clock.advance(0.02)
    assert link.snapshot().no_response


def test_not_running_is_never_no_response(ports, clock):
    link = Link(open_port=ports, clock=clock)
    clock.advance(10)
    snapshot = link.snapshot()
    assert not snapshot.running and not snapshot.no_response and snapshot.live_state is None


def test_listener_gets_every_frame_and_its_failure_does_not_stop_the_link(ports, clock):
    seen = []

    def listener(state, controls):
        seen.append(state.seq)
        raise RuntimeError("disk full")

    link = Link(open_port=ports, clock=clock, on_status=listener)
    link._begin("COM9", 0.02)
    ports.current.incoming += status_frame(seq=1) + status_frame(seq=2)
    link._step()
    assert seen == [1, 2]
    link._step()
    assert len(ports.current.written) == 2


def test_connect_reports_a_failed_first_open(ports, clock):
    link = Link(open_port=ports, clock=clock)
    ports.fail = serial.SerialException("no such port")
    with pytest.raises(serial.SerialException):
        link.connect("COM404", 0.02)
    assert not link.snapshot().running


def test_send_rejects_a_wrong_field_count(link):
    with pytest.raises(ValueError):
        link.send((1, 2, 3))


def test_thread_over_pyserial_loop_ignores_its_own_echo_and_reads_the_car():
    loop = serial.serial_for_url("loop://", timeout=0, write_timeout=0.1)
    link = Link(open_port=lambda device: loop)
    link.connect("loop://", 0.01)
    try:
        link.send((11, 22, 33, 44, 55))
        assert wait_for(lambda: link.snapshot().tx_bytes >= 14 * 5)
        loop.write(status_frame(seq=42, gear=3))
        assert wait_for(lambda: link.snapshot().state is not None)
        snapshot = link.snapshot()
        assert snapshot.state.seq == 42 and snapshot.connected
    finally:
        link.disconnect()
    assert not link.snapshot().running
    assert not loop.is_open


def test_thread_sends_at_the_requested_period():
    port = FakePort()
    link = Link(open_port=lambda device: port)
    link.connect("fake", 0.02)
    time.sleep(0.5)
    link.disconnect()
    assert 15 <= len(port.written) <= 26


def test_counts_frames_rates_and_sequence_gaps(link, ports, clock):
    for seq in (10, 11, 14):  # 12 and 13 never arrive
        ports.current.incoming += status_frame(seq=seq)
        link._step()
        clock.advance(0.05)
    snap = link.snapshot()
    assert (snap.tx_frames, snap.rx_frames, snap.seq_gaps) == (3, 3, 2)
    assert snap.rx_hz == snap.tx_hz == 3.0


def test_sequence_counter_wraps_without_a_gap(link, ports, clock):
    for seq in (254, 255, 0, 1):
        ports.current.incoming += status_frame(seq=seq)
        link._step()
        clock.advance(0.05)
    assert link.snapshot().seq_gaps == 0


def test_no_gap_is_counted_across_a_silence(link, ports, clock):
    ports.current.incoming += status_frame(seq=5)
    link._step()
    clock.advance(2.0)
    ports.current.incoming += status_frame(seq=9)
    link._step()
    assert link.snapshot().seq_gaps == 0


def test_rates_fall_to_zero_after_the_window(link, ports, clock):
    ports.current.incoming += status_frame(seq=1)
    link._step()
    clock.advance(1.5)
    snap = link.snapshot()
    assert snap.rx_hz == snap.tx_hz == 0.0


def test_a_corrupted_frame_is_counted_as_rejected(link, ports):
    bad = bytearray(status_frame(seq=3))
    bad[5] ^= 0xFF
    ports.current.incoming += bytes(bad) + status_frame(seq=4)
    link._step()
    snap = link.snapshot()
    assert snap.rejected_frames == 1 and snap.rx_frames == 1 and snap.state.seq == 4


def test_a_cue_rides_after_the_next_three_control_frames_then_stops(link, ports):
    from carlink.link import CUE_REPEATS
    from carlink.protocol import Cue, encode_cue
    link.send_cue(Cue.WELCOME)
    for _ in range(CUE_REPEATS + 1):
        link._step()
    control = encode_control(NEUTRAL_CONTROLS)
    assert ports.current.written == [control + encode_cue(Cue.WELCOME, 1)] * CUE_REPEATS + [control]
    assert link.snapshot().tx_frames == CUE_REPEATS + 1


def test_a_newer_cue_replaces_the_pending_one_and_counts_on_across_reconnects(link, ports):
    from carlink.protocol import Cue, encode_cue
    link.send_cue(Cue.DENIED)
    link.send_cue(Cue.LOCKED)
    link._step()
    assert ports.current.written[-1].endswith(encode_cue(Cue.LOCKED, 2))
    link.disconnect()
    link._begin("COM9", 0.02)
    link._step()
    assert ports.current.written[-1] == encode_control(NEUTRAL_CONTROLS)
    link.send_cue(Cue.GOODBYE)
    link._step()
    assert ports.current.written[-1].endswith(encode_cue(Cue.GOODBYE, 3))


def test_the_cars_console_lines_reach_the_snapshot(link, ports):
    ports.current.incoming += b"# reset: watchdog\r\n" + status_frame(seq=1)
    link._step()
    assert [text for _, text in link.snapshot().console] == ["reset: watchdog"]


BANNER = b"#RC-CAR 2026.12.07.1 front=0 speed=0\r\n"


def feed(link, ports, clock, data, dt=0.05):
    ports.current.incoming += data
    link._step()
    clock.advance(dt)


def run_frames(link, ports, clock, first, last, **fields):
    for seq in range(first, last + 1):
        feed(link, ports, clock, status_frame(seq=seq % 256, **fields))


@pytest.mark.parametrize("error, cause", [
    (serial.SerialException(errno.ENOENT, "could not open port: No such file or directory"), "gone"),
    (serial.SerialException(errno.ENXIO, "Device not configured"), "gone"),
    (serial.SerialException(errno.EBUSY, "Resource busy"), "busy"),
    (serial.SerialException(errno.EACCES, "Permission denied"), "busy"),
    (serial.SerialException(errno.EAGAIN, "Could not exclusively lock port"), "busy"),
    (serial.SerialException("could not open port 'COM5': PermissionError(13, 'Access is denied.', None, 5)"), "busy"),
    (serial.SerialException("could not open port 'COM5': FileNotFoundError(2, 'The system cannot find the file', None, 2)"), "gone"),
    (serial.SerialException("something else"), "other"),
    (ValueError("Port must be configured"), "other"),
])
def test_an_open_failure_is_mapped_to_its_cause(error, cause):
    assert open_failure_cause(error) == cause


def test_a_failed_first_connect_stays_in_the_snapshot_with_its_cause(ports, clock):
    link = Link(open_port=ports, clock=clock)
    ports.fail = serial.SerialException(errno.EBUSY, "could not open port: Resource busy")
    with pytest.raises(serial.SerialException):
        link.connect("/dev/cu.usbmodem1101", 0.02)
    snapshot = link.snapshot()
    assert not snapshot.running and "Resource busy" in snapshot.error and snapshot.error_cause == "busy"
    assert snapshot.device == "/dev/cu.usbmodem1101"
    ports.fail = None
    link.connect("/dev/cu.usbmodem1101", 0.02)
    try:
        assert link.snapshot().error == "" and link.snapshot().error_cause == ""
    finally:
        link.disconnect()


def test_a_port_that_worked_and_then_failed_is_gone_even_when_the_os_says_access_denied(link, ports):
    ports.current.write_error = serial.SerialException(errno.EACCES, "WriteFile failed (PermissionError(13))")
    link._step()
    assert link.snapshot().error_cause == "gone"


def test_each_new_port_error_is_logged_once_and_the_recovery_too(link, ports, clock, caplog):
    caplog.set_level("INFO", logger="carlink.link")
    ports.current.write_error = serial.SerialException(errno.ENXIO, "Device not configured")
    link._step()
    ports.fail = serial.SerialException(errno.ENOENT, "No such file")
    for _ in range(3):
        clock.advance(1.1)
        link._step()
    ports.fail = None
    clock.advance(1.1)
    link._step()
    messages = [r.getMessage() for r in caplog.records if r.name == "carlink.link"]
    assert [m.split(":")[0] for m in messages] == ["port COM9", "port COM9", "port COM9 open again"]
    assert "(gone)" in messages[0] and "(gone)" in messages[1]


def test_the_port_is_opened_exclusively_at_the_cars_baud_rate(monkeypatch):
    seen = {}
    monkeypatch.setattr(serial, "serial_for_url", lambda device, **kwargs: seen.update(device=device, **kwargs))
    link_module.open_serial("/dev/cu.usbmodem1101")
    assert seen["exclusive"] is True and seen["baudrate"] == link_module.SERIAL_BAUD == 115200


def test_bytes_without_a_frame_are_counted_until_a_frame_arrives(link, ports, clock):
    feed(link, ports, clock, b"\x01\x02\x03" * 10)
    feed(link, ports, clock, b"\x04" * 5)
    assert link.snapshot().stray_bytes == 35
    feed(link, ports, clock, status_frame(seq=1))
    assert link.snapshot().stray_bytes == 0


def test_signal_lost_is_timed_while_the_car_keeps_reporting_it(link, ports, clock):
    run_frames(link, ports, clock, 1, 20, status=int(Status.SIGNAL_LOST))
    assert link.snapshot().signal_lost_s == pytest.approx(1.0, abs=0.06)
    feed(link, ports, clock, status_frame(seq=21))
    assert link.snapshot().signal_lost_s == 0.0


def test_the_first_frame_time_and_the_banners_sketch_version_are_kept(link, ports, clock):
    assert link.snapshot().first_frame_at is None and link.snapshot().sketch_version == ""
    feed(link, ports, clock, status_frame(seq=1) + BANNER)
    first = link.snapshot()
    assert first.first_frame_at is not None and first.sketch_version == "2026.12.07.1"
    run_frames(link, ports, clock, 2, 40)
    assert link.snapshot().first_frame_at == first.first_frame_at and link.snapshot().sketch_version == "2026.12.07.1"


def test_a_banner_after_the_status_numbers_began_again_is_a_restart_and_leaves_no_phantom_gaps(link, ports, clock, caplog):
    caplog.set_level("WARNING", logger="carlink.link")
    feed(link, ports, clock, status_frame(seq=1) + BANNER)
    run_frames(link, ports, clock, 2, 120)
    assert link.snapshot().car_restarts == 0
    clock.advance(0.1)                                   # the supply dipped: the UNO reboots
    feed(link, ports, clock, status_frame(seq=0) + BANNER)
    run_frames(link, ports, clock, 1, 30)
    snapshot = link.snapshot()
    assert snapshot.car_restarts == 1 and snapshot.car_restarted_at is not None
    assert snapshot.seq_gaps == 0
    assert any("car restarted" in r.getMessage() for r in caplog.records)


def test_opening_the_port_resets_the_car_and_is_not_a_restart(link, ports, clock):
    feed(link, ports, clock, status_frame(seq=0) + BANNER)
    run_frames(link, ports, clock, 1, 60)
    assert link.snapshot().car_restarts == 0


def test_the_banner_the_car_prints_when_its_link_comes_back_is_not_a_restart(link, ports, clock):
    feed(link, ports, clock, status_frame(seq=1) + BANNER)
    run_frames(link, ports, clock, 2, 120)
    clock.advance(0.4)                                   # a radio dropout; the car did not restart
    feed(link, ports, clock, status_frame(seq=130) + BANNER)
    run_frames(link, ports, clock, 131, 200)
    assert link.snapshot().car_restarts == 0


def test_a_second_restart_is_counted_and_a_banner_alone_or_a_jump_alone_is_not(link, ports, clock):
    feed(link, ports, clock, status_frame(seq=1) + BANNER)
    run_frames(link, ports, clock, 2, 100)
    feed(link, ports, clock, status_frame(seq=0) + BANNER)
    run_frames(link, ports, clock, 1, 100)
    feed(link, ports, clock, status_frame(seq=0) + BANNER)
    assert link.snapshot().car_restarts == 2
    run_frames(link, ports, clock, 1, 100)
    feed(link, ports, clock, status_frame(seq=BOOT_SEQ_FRAMES))        # numbers jump back, no banner
    assert link.snapshot().car_restarts == 2


def test_a_restart_is_seen_when_the_first_frames_were_lost(link, ports, clock):
    feed(link, ports, clock, status_frame(seq=1) + BANNER)
    run_frames(link, ports, clock, 2, 120)
    clock.advance(0.3)
    feed(link, ports, clock, BANNER)                     # seq 0 never arrived
    run_frames(link, ports, clock, 2, 30)
    assert link.snapshot().car_restarts == 1
