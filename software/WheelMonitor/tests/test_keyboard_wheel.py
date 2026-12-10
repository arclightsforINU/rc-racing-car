from wheel.keyboard import (ACCEL, BRAKE, PEDAL_FULL_S, STEER_FULL_S, STEER_LEFT, STEER_RETURN_S, STEER_RIGHT,
                            TAP_S, KeyboardBackend, button)
from wheel.reading import CENTRE, CENTRED, FULL

from helpers import FakeClock


def make():
    clock = FakeClock()
    return KeyboardBackend(clock), clock


def test_a_held_steering_key_reaches_full_lock_and_comes_back_when_let_go():
    keyboard, clock = make()
    keyboard.press(STEER_RIGHT)
    clock.advance(STEER_FULL_S / 2)
    half = keyboard.read(0).steering
    assert CENTRE < half < FULL
    clock.advance(STEER_FULL_S)
    assert keyboard.read(0).steering == FULL
    keyboard.release(STEER_RIGHT)
    clock.advance(STEER_RETURN_S)
    assert keyboard.read(0).steering == CENTRE
    keyboard.press(STEER_LEFT)
    clock.advance(STEER_FULL_S * 2)
    assert keyboard.read(0).steering == 0


def test_pedals_travel_while_held_and_buttons_and_dpad_follow_the_keys():
    keyboard, clock = make()
    for control in (ACCEL, button(13), "dpad left"):
        keyboard.press(control)
    clock.advance(PEDAL_FULL_S)
    reading = keyboard.read(0)
    assert (reading.accel, reading.brake, reading.buttons, reading.dpad) == (FULL, 0, 1 << 12, 27000)
    keyboard.release("dpad left")
    keyboard.press(BRAKE)
    clock.advance(1.0)
    reading = keyboard.read(0)
    assert reading.brake == FULL and reading.dpad == CENTRED


def test_a_tap_reads_as_pressed_for_as_long_as_a_quick_press_of_a_real_button():
    keyboard, clock = make()
    keyboard.press(button(13))
    keyboard.release(button(13))
    assert keyboard.read(0).buttons == 1 << 12
    clock.advance(TAP_S * 0.9)
    assert keyboard.read(0).buttons == 1 << 12
    clock.advance(TAP_S * 0.2)
    assert keyboard.read(0).buttons == 0
