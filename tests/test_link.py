import time

import pytest
import serial

from carlink.link import Link
from carlink.protocol import NEUTRAL_CONTROLS, encode_control
from helpers import FakeClock, FakePort, status_frame, wait_for


class Ports:
    """Hands out FakePorts; `fail` makes the next opens raise."""

    def __init__(self):
        self.opened = []
        self.fail = None

    def __call__(self, device, baud):
        if self.fail:
            raise self.fail
        port = FakePort()
        self.opened.append((device, baud, port))
        return port

    @property
    def current(self):
        return self.opened[-1][2]


@pytest.fixture
def ports():
    return Ports()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def link(ports, clock):
    link = Link(open_port=ports, clock=clock)
    link._begin("COM9", 115200, 0.02)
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
    link.send((100, 200, 0, 0x20, 4500))
    link.send((100, 200, 300, 0x20, 4500))
    link._step()
    assert ports.current.written[-1] == encode_control((100, 200, 300, 0x20, 4500))
    if lose == "drop":
        link.drop_controls()
    else:
        clock.advance(1.0)
    link._step()
    link.send((7, 8, 9, 1, 0))
    link._step()
    assert ports.current.written[-1] == encode_control((7, 8, 0, 1, 0))
    assert not link.snapshot().wheel_lost
    link.send((7, 8, 0, 1, 0))
    link.send((7, 8, 9, 1, 0))
    link._step()
    assert ports.current.written[-1] == encode_control((7, 8, 9, 1, 0))


def test_the_first_wheel_reading_also_needs_the_pedal_released(link, ports):
    link.send((7, 8, 9, 1, 0))
    link._step()
    assert ports.current.written[-1] == encode_control((7, 8, 0, 1, 0))


def test_dropping_the_wheel_sends_neutral_at_once(link, ports):
    link.send((100, 200, 300, 0x20, 4500))
    link.drop_controls()
    link._step()
    assert ports.current.written == [encode_control(NEUTRAL_CONTROLS)]
    assert link.snapshot().wheel_lost


def test_controls_timeout_is_configurable(ports, clock):
    link = Link(open_port=ports, clock=clock, control_timeout_s=1.0)
    link._begin("COM9", 115200, 0.02)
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
    link = Link(open_port=lambda device, baud: port, clock=FakeClock())
    link._begin("socket://x", 115200, 0.02)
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

    def listener(state):
        seen.append(state.seq)
        raise RuntimeError("disk full")

    link = Link(open_port=ports, clock=clock, on_status=listener)
    link._begin("COM9", 115200, 0.02)
    ports.current.incoming += status_frame(seq=1) + status_frame(seq=2)
    link._step()
    assert seen == [1, 2]
    link._step()
    assert len(ports.current.written) == 2


def test_connect_reports_a_failed_first_open(ports, clock):
    link = Link(open_port=ports, clock=clock)
    ports.fail = serial.SerialException("no such port")
    with pytest.raises(serial.SerialException):
        link.connect("COM404", 115200, 0.02)
    assert not link.snapshot().running


def test_send_rejects_a_wrong_field_count(link):
    with pytest.raises(ValueError):
        link.send((1, 2, 3))


def test_thread_over_pyserial_loop_ignores_its_own_echo_and_reads_the_car():
    loop = serial.serial_for_url("loop://", timeout=0, write_timeout=0.1)
    link = Link(open_port=lambda device, baud: loop)
    link.connect("loop://", 115200, 0.01)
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
    link = Link(open_port=lambda device, baud: port)
    link.connect("fake", 115200, 0.02)
    time.sleep(0.5)
    link.disconnect()
    assert 15 <= len(port.written) <= 26
