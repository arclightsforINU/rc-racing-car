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


def test_turning_the_potentiometer_down_lowers_the_cap_the_car_reports(executable):
    car = SimulatedCar(executable)
    port = car.open(DEVICE)
    parser = StatusFrameParser()
    try:
        drive(port, parser, NEUTRAL_CONTROLS, 3.5)
        drive(port, parser, IGNITION, 0.2)
        drive(port, parser, BRAKE_FULL, 2.5)
        drive(port, parser, (0x8000, 0xFFFF, 0, 1 << 0, 0xFFFF), 0.2)   # left paddle: P -> R, cap 30
        full = drive(port, parser, BRAKE_FULL, 1.0)[-1]
        car.set("pot", 0)
        down = drive(port, parser, BRAKE_FULL, 1.5)[-1]
        assert (full.gear, full.gear_pot_cap_pct, down.gear_pot_cap_pct) == (Gear.R, 30, 6)   # 20 % of 30
    finally:
        port.close()


def test_closing_the_port_ends_the_program_and_only_the_simulated_port_opens(executable):
    car = SimulatedCar(executable)
    port = car.open(DEVICE)
    port.close()
    assert port._process.poll() is not None
    with pytest.raises(OSError):
        car.open("COM5")
