"""macOS wheel reader: IOKit HID directly (macos_hid), with pygame/SDL for wheels IOKit does not list.

SDL is used only while IOKit has access and finds no T98; without Input Monitoring access neither
can read, so the permission message is reported instead.
"""
from __future__ import annotations

import logging
import os
from typing import Dict, List, Optional

from .macos_hid import K_IOHID_ACCESS_GRANTED, MacHIDControllerBackend, MacHIDError
from .reading import BUTTON_COUNT, CENTRED, FULL, WheelDevice, WheelReading

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI", "0")

# SDL axis and hat numbers for the T98 in PC mode.
STEERING_AXIS = 0
BRAKE_AXIS = 1
ACCELERATOR_AXIS = 2
HAT_INDEX = 0
HAT_TO_DPAD = {(0, 1): 0, (1, 1): 4500, (1, 0): 9000, (1, -1): 13500,
               (0, -1): 18000, (-1, -1): 22500, (-1, 0): 27000, (-1, 1): 31500}

_log = logging.getLogger(__name__)


def _axis_to_u16(value: float) -> int:
    clamped = max(-1.0, min(1.0, float(value)))
    return int(round((clamped + 1.0) * 32767.5))


class _SdlReader:
    def __init__(self) -> None:
        import pygame
        self._pygame = pygame
        self._joysticks: Dict[int, object] = {}
        try:
            pygame.display.init()
            pygame.display.set_mode((1, 1), flags=pygame.HIDDEN)
        except pygame.error:
            _log.exception("pygame hidden display (joystick event pump) failed")
        pygame.joystick.init()

    def _pump(self) -> None:
        if self._pygame.display.get_init():
            try:
                self._pygame.event.pump()
            except self._pygame.error:
                pass

    def _joystick(self, index: int):
        joystick = self._joysticks.get(index)
        if joystick is None:
            joystick = self._pygame.joystick.Joystick(index)
            joystick.init()
            self._joysticks[index] = joystick
        return joystick

    def devices(self) -> List[WheelDevice]:
        self._pump()
        try:
            count = self._pygame.joystick.get_count()
            for stale in set(self._joysticks) - set(range(count)):
                self._joysticks.pop(stale, None)
            return [WheelDevice(index, self._joystick(index).get_name()) for index in range(count)]
        except self._pygame.error:
            _log.exception("SDL controller enumeration failed")
            return []

    def read(self, index: int) -> Optional[WheelReading]:
        pygame = self._pygame
        try:
            self._pump()
            if index >= pygame.joystick.get_count():
                self._joysticks.pop(index, None)
                return None
            joystick = self._joystick(index)
            axes = joystick.get_numaxes()

            def axis(number: int, released: float) -> int:
                return _axis_to_u16(joystick.get_axis(number) if number < axes else released)

            buttons = 0
            for number in range(min(BUTTON_COUNT, joystick.get_numbuttons())):
                if joystick.get_button(number):
                    buttons |= 1 << number
            dpad = HAT_TO_DPAD.get(joystick.get_hat(HAT_INDEX), CENTRED) if joystick.get_numhats() > HAT_INDEX else CENTRED
            return WheelReading(axis(STEERING_AXIS, 0.0), FULL - axis(BRAKE_AXIS, 1.0),
                                FULL - axis(ACCELERATOR_AXIS, 1.0), buttons, dpad)
        except pygame.error:
            _log.exception("SDL controller read failed for device %s", index)
            self._joysticks.pop(index, None)
            return None

    def close(self) -> None:
        self._pygame.joystick.quit()


class MacBackend:
    def __init__(self) -> None:
        self._direct: Optional[MacHIDControllerBackend] = None
        try:
            self._direct = MacHIDControllerBackend(request_access=True)
        except MacHIDError:
            _log.exception("IOKit backend could not start")
        self._sdl: Optional[_SdlReader] = None
        self._using_sdl = False

    @property
    def label(self) -> str:
        return "SDL" if self._using_sdl else "IOKit"

    def _sdl_reader(self) -> _SdlReader:
        if self._sdl is None:
            self._sdl = _SdlReader()
        return self._sdl

    def devices(self) -> List[WheelDevice]:
        if self._direct is not None:
            found = [WheelDevice(ref, name) for ref, name in self._direct.list_controllers()]
            if found:
                self._using_sdl = False
                return found
            if self._direct.access_status != K_IOHID_ACCESS_GRANTED:
                self._using_sdl = False
                return []
        self._using_sdl = True
        return self._sdl_reader().devices()

    def read(self, device_id: int) -> Optional[WheelReading]:
        if self._using_sdl:
            return self._sdl_reader().read(device_id)
        return self._direct.read(device_id) if self._direct is not None else None

    def problem(self) -> str:
        if self._direct is None:
            return ""
        return self._direct.permission_message or self._direct.last_error

    def close(self) -> None:
        if self._direct is not None:
            self._direct.close()
        if self._sdl is not None:
            self._sdl.close()
