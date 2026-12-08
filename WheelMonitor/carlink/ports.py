"""What the program knows about a serial port before the car has answered on it: how the car is
reached through it (USB cable or Bluetooth) and whether it cannot be the car's port at all.

The kind picks every fault text (carlink.faults), so a USB port never gets Bluetooth advice.
"""
from __future__ import annotations

import re
from typing import Callable, Dict, List, Optional, Tuple

ARDUINO, BLUETOOTH, OTHER = "arduino", "bluetooth", "other"
KINDS = (ARDUINO, BLUETOOTH, OTHER)

# USB vendor ids of UNO boards and their usual USB-serial chips.
ARDUINO_VIDS = {0x2341, 0x2A03, 0x1A86, 0x10C4, 0x0403}

# A paired HC-06 is listed under the name it advertises: HC-06 unless it was renamed.
_BLUETOOTH_TEXT = re.compile(r"bluetooth|BTHENUM|HC-0\d", re.IGNORECASE)
# Windows lists one incoming and one outgoing port per paired device; the incoming one has no
# remote address (twelve zeros before the "_" in its hardware id). macOS names it
# Bluetooth-Incoming-Port.
_INCOMING = re.compile(r"&0{12}_|Bluetooth-Incoming-Port", re.IGNORECASE)

# First match wins.
_KINDS: Tuple[Tuple[Callable[[Optional[int], str], bool], str], ...] = (
    (lambda vid, text: vid in ARDUINO_VIDS, ARDUINO),
    (lambda vid, text: bool(_BLUETOOTH_TEXT.search(text)), BLUETOOTH),
)


def port_kind(vid: Optional[int], device: str = "", description: str = "", hwid: str = "") -> str:
    text = " ".join((device, description, hwid))
    return next((kind for matches, kind in _KINDS if matches(vid, text)), OTHER)


def describe(device: str, description: str, vid: Optional[int], hwid: str) -> Dict:
    """One row of backend.ports."""
    return {"device": device, "description": description, "kind": port_kind(vid, device, description, hwid),
            "notCar": bool(_INCOMING.search(f"{device} {hwid}"))}


def list_serial_ports() -> List[Dict]:
    from serial.tools import list_ports
    return [describe(p.device, p.description or "", p.vid, p.hwid or "")
            for p in sorted(list_ports.comports(), key=lambda p: p.device)]
