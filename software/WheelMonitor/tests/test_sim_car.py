"""The simulated car of the demo build: the car's own code, built for this computer, answering over
the same frames as the UNO."""
import shutil
import sys
import time
from pathlib import Path

import pytest

from carlink.car_state import Gear, Status
from carlink.protocol import NEUTRAL_CONTROLS, StatusFrameParser, encode_control
from carlink.sim_car import DEVICE, SimulatedCar
from helpers import needs_sketch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_car_sim  # noqa: E402

pytestmark = [needs_sketch, pytest.mark.skipif(not any(shutil.which(c) for c in ("c++", "g++", "clang++")),
                                               reason="no C++ compiler")]

BRAKE_FULL = (0x8000, 0xFFFF, 0, 0, 0xFFFF)
IGNITION = (0x8000, 0xFFFF, 0, 1 << 12, 0xFFFF)


@pytest.fixture(scope="module")
def executable(tmp_path_factory):
    out = tmp_path_factory.mktemp("sim")
    assert build_car_sim.build(out) == 0
    return out / build_car_sim.EXECUTABLE


def drive(port, parser, controls, seconds):
    """Sends controls every 20 ms for `seconds`; returns the status frames received meanwhile."""
    states = []
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        port.write(encode_control(controls))
        states += parser.feed(port.read(4096))
        time.sleep(0.02)
    return states


def test_the_simulated_car_boots_and_switches_the_ignition_on_like_the_car(executable):
    car = SimulatedCar(executable)
    port = car.open(DEVICE)
    parser = StatusFrameParser()
    try:
        drive(port, parser, NEUTRAL_CONTROLS, 3.5)            # the ESC's arming time
        assert any(line.startswith("RC-CAR ") for line in parser.take_lines())
        drive(port, parser, IGNITION, 0.2)
        states = drive(port, parser, BRAKE_FULL, 2.5)
        assert Status.IGNITION in states[-1].status and states[-1].gear == Gear.P
    finally:
        port.close()


def test_the_obstacle_behind_moves_the_rear_distance(executable):
    car = SimulatedCar(executable)
    port = car.open(DEVICE)
    parser = StatusFrameParser()
    try:
        drive(port, parser, NEUTRAL_CONTROLS, 3.5)
        drive(port, parser, IGNITION, 0.2)
        drive(port, parser, BRAKE_FULL, 2.5)
        drive(port, parser, (0x8000, 0xFFFF, 0, 1 << 0, 0xFFFF), 0.2)   # left paddle: P -> R
        before = drive(port, parser, BRAKE_FULL, 1.0)[-1]
        car.move_obstacle(-40)
        after = drive(port, parser, BRAKE_FULL, 1.0)[-1]
        assert before.gear == Gear.R and after.rear_cm == pytest.approx(before.rear_cm - 40, abs=2)
    finally:
        port.close()


def test_the_potentiometer_sets_the_max_output_end_to_end_and_the_car_reports_it(executable):
    car = SimulatedCar(executable)
    port = car.open(DEVICE)
    parser = StatusFrameParser()
    try:
        drive(port, parser, NEUTRAL_CONTROLS, 3.5)
        drive(port, parser, IGNITION, 0.2)
        reported = []
        for pot in (1023, 512, 0):
            car.set("pot", pot)
            reported.append(drive(port, parser, BRAKE_FULL, 1.0)[-1].max_output_pct)
        assert reported == [100, 50, 0]
    finally:
        port.close()


def test_half_the_accelerator_gives_a_fifth_of_the_gears_output_on_the_log_taper(executable):
    """The pedal doubles the output every quarter of its travel, so half way is (2^2 - 1) / (2^4 - 1) = 20 %."""
    car = SimulatedCar(executable)
    port = car.open(DEVICE)
    parser = StatusFrameParser()
    try:
        drive(port, parser, NEUTRAL_CONTROLS, 3.5)
        drive(port, parser, IGNITION, 0.2)
        drive(port, parser, BRAKE_FULL, 2.5)
        drive(port, parser, (0x8000, 0xFFFF, 0, 1 << 1, 0xFFFF), 0.2)   # right paddle: P -> 1
        drive(port, parser, NEUTRAL_CONTROLS, 0.2)
        state = drive(port, parser, (0x8000, 0, 0x8000, 0, 0xFFFF), 1.0)[-1]
        assert (state.gear, state.output) == (Gear.FIRST, 10)             # first gear: half of a full max output
    finally:
        port.close()


def test_closing_the_port_ends_the_program_and_only_the_simulated_port_opens(executable):
    car = SimulatedCar(executable)
    port = car.open(DEVICE)
    port.close()
    assert port._process.poll() is not None
    with pytest.raises(OSError):
        car.open("COM5")
