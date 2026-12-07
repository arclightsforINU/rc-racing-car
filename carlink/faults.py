"""What is wrong with the connection to the car, and which text says so.

link_fault() names the cause (a reason). The text for a reason depends on how the car is reached,
so a text key is the reason plus the port kind: fault_key("no_response", "bluetooth") is
"no_response.bluetooth", and the strings hold that key for every kind (health.reason.<key>,
alert.<key>.title). The advice for a Bluetooth port never mentions the USB cable, and the other
way round.
"""
from __future__ import annotations

from typing import Dict

from .ports import KINDS
from .protocol import STATUS_FRAME_SIZE

# Reasons whose text depends on the port kind; the others read the same on every port.
STAGED = ("port_gone", "port_error", "no_response", "noise", "signal_lost")
PORT_REASONS = ("port_gone", "port_busy", "port_error")   # the port itself is not usable
LINK_REASONS = ("no_response", "noise", "signal_lost")    # the port is open, the car is not heard
REASONS = PORT_REASONS + LINK_REASONS

# Bytes that arrive with no valid status frame among them: two frames' worth is a stream, not a
# torn frame left over from the last one.
NOISE_BYTES = 2 * STATUS_FRAME_SIZE
# The car reports that it receives no controls; shorter than this is the normal start-up.
SIGNAL_LOST_FAIL_S = 2.0


def _key(reason: str, kind: str) -> str:
    return f"{reason}.{kind}" if reason in STAGED else reason


FAULT_KEY: Dict[tuple, str] = {(reason, kind): _key(reason, kind) for reason in REASONS for kind in KINDS}
# Every key, with the reason it names.
FAULT_KEYS: Dict[str, str] = {key: reason for (reason, _), key in FAULT_KEY.items()}


def fault_key(reason: str, kind: str) -> str:
    return FAULT_KEY[(reason, kind)]


# LinkSnapshot.error_cause -> reason
_PORT_CAUSE = {"gone": "port_gone", "busy": "port_busy", "other": "port_error"}


def link_fault(link) -> str:
    """The most basic thing wrong with the link, as a reason, or "" (a LinkSnapshot is read)."""
    if link.error or (link.running and not link.connected):
        return _PORT_CAUSE[link.error_cause]
    if not link.running:
        return ""
    if link.no_response:
        return "noise" if link.stray_bytes >= NOISE_BYTES else "no_response"
    return "signal_lost" if link.signal_lost_s >= SIGNAL_LOST_FAIL_S else ""
