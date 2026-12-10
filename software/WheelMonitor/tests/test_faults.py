from types import SimpleNamespace

import pytest

from carlink import faults
from carlink.ports import KINDS


def link(**fields):
    return SimpleNamespace(**{"running": True, "connected": True, "error": "", "error_cause": "", "no_response": False,
                              "stray_bytes": 0, "signal_lost_s": 0.0, **fields})


@pytest.mark.parametrize("fields, reason", [
    (dict(), ""),
    (dict(running=False), ""),
    (dict(connected=False, error="x", error_cause="gone"), "port_gone"),
    (dict(connected=False, error="x", error_cause="busy"), "port_busy"),
    (dict(connected=False, error="x", error_cause="other"), "port_error"),
    (dict(running=False, error="x", error_cause="busy"), "port_busy"),        # the first connect failed
    (dict(no_response=True), "no_response"),
    (dict(no_response=True, stray_bytes=faults.NOISE_BYTES - 1), "no_response"),
    (dict(no_response=True, stray_bytes=faults.NOISE_BYTES), "noise"),
    (dict(signal_lost_s=faults.SIGNAL_LOST_FAIL_S - 0.1), ""),
    (dict(signal_lost_s=faults.SIGNAL_LOST_FAIL_S), "signal_lost"),
    (dict(connected=False, error="x", error_cause="gone", no_response=True), "port_gone"),   # the port first
])
def test_the_link_fault_is_the_most_basic_cause(fields, reason):
    assert faults.link_fault(link(**fields)) == reason


def test_every_reason_has_a_key_for_every_port_kind_and_only_the_staged_ones_differ_by_kind():
    for reason in faults.REASONS:
        keys = {faults.fault_key(reason, kind) for kind in KINDS}
        assert len(keys) == (len(KINDS) if reason in faults.STAGED else 1)
    assert faults.fault_key("no_response", "bluetooth") == "no_response.bluetooth"
    assert faults.fault_key("port_busy", "bluetooth") == "port_busy"
