"""Windows wheel reader: the winmm joystick API (joyGetPosEx), as the original WheelMonitor used."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from typing import List, Optional

from .reading import FULL, WheelDevice, WheelReading

MMSYSERR_NOERROR = 0
JOYERR_NOERROR = 0
JOY_RETURNALL = 0x000000FF


class JOYINFOEX(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
        ("dwXpos", wintypes.DWORD), ("dwYpos", wintypes.DWORD), ("dwZpos", wintypes.DWORD),
        ("dwRpos", wintypes.DWORD), ("dwUpos", wintypes.DWORD), ("dwVpos", wintypes.DWORD),
        ("dwButtons", wintypes.DWORD), ("dwButtonNumber", wintypes.DWORD), ("dwPOV", wintypes.DWORD),
        ("dwReserved1", wintypes.DWORD), ("dwReserved2", wintypes.DWORD),
    ]


class JOYCAPS(ctypes.Structure):
    _fields_ = [
        ("wMid", wintypes.WORD), ("wPid", wintypes.WORD),
        ("szPname", wintypes.WCHAR * 32),
        ("wXmin", wintypes.UINT), ("wXmax", wintypes.UINT),
        ("wYmin", wintypes.UINT), ("wYmax", wintypes.UINT),
        ("wZmin", wintypes.UINT), ("wZmax", wintypes.UINT),
        ("wNumButtons", wintypes.UINT),
        ("wPeriodMin", wintypes.UINT), ("wPeriodMax", wintypes.UINT),
        ("wRmin", wintypes.UINT), ("wRmax", wintypes.UINT),
        ("wUmin", wintypes.UINT), ("wUmax", wintypes.UINT),
        ("wVmin", wintypes.UINT), ("wVmax", wintypes.UINT),
        ("wCaps", wintypes.UINT),
        ("wMaxAxes", wintypes.UINT), ("wNumAxes", wintypes.UINT),
        ("wMaxButtons", wintypes.UINT),
        ("szRegKey", wintypes.WCHAR * 32),
        ("szOEMVxD", wintypes.WCHAR * 260),
    ]


class WinmmBackend:
    label = "winmm"

    def __init__(self) -> None:
        self._winmm = ctypes.WinDLL("winmm")
        self._winmm.joyGetNumDevs.restype = wintypes.UINT
        self._winmm.joyGetPosEx.argtypes = [wintypes.UINT, ctypes.POINTER(JOYINFOEX)]
        self._winmm.joyGetDevCapsW.argtypes = [wintypes.UINT, ctypes.POINTER(JOYCAPS), wintypes.UINT]

    def _position(self, device_id: int) -> Optional[JOYINFOEX]:
        info = JOYINFOEX(ctypes.sizeof(JOYINFOEX), JOY_RETURNALL)
        if self._winmm.joyGetPosEx(device_id, ctypes.byref(info)) != JOYERR_NOERROR:
            return None
        return info

    def devices(self) -> List[WheelDevice]:
        found = []
        for device_id in range(self._winmm.joyGetNumDevs()):
            if self._position(device_id) is None:
                continue
            caps = JOYCAPS()
            result = self._winmm.joyGetDevCapsW(device_id, ctypes.byref(caps), ctypes.sizeof(caps))
            name = caps.szPname if result == MMSYSERR_NOERROR else ""
            found.append(WheelDevice(device_id, name or f"Game controller {device_id + 1}"))
        return found

    def read(self, device_id: int) -> Optional[WheelReading]:
        info = self._position(device_id)
        if info is None:
            return None
        # T98 in PC mode: X steering, Y brake, R accelerator; pedals read FULL when released.
        return WheelReading(info.dwXpos, FULL - info.dwYpos, FULL - info.dwRpos,
                            info.dwButtons, info.dwPOV & 0xFFFF)

    def problem(self) -> str:
        return ""

    def close(self) -> None:
        pass
