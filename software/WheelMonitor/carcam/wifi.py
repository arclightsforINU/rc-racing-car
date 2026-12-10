"""Joins the camera's Wi-Fi network with the operating system's own tools.

The ESP32-CAM is an access point, so the laptop must leave its current network to reach it; the
internet is gone until the user switches back. JOINERS holds one function per platform
(sys.platform); each builds its commands with the pure functions below and runs them through
`run` (subprocess.run in the program, a fake in tests).
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Callable, Dict, List
from xml.sax.saxutils import escape

from .snapshot import FAILED, JOINED, JOINING, UNSUPPORTED, WifiStatus

SSID = "RC-CAM"
PASSWORD = "rccar1234"
COMMAND_TIMEOUT_S = 30.0
# Names macOS gives the Wi-Fi hardware port in `networksetup -listallhardwareports`.
MAC_WIFI_PORTS = ("Wi-Fi", "AirPort")

Run = Callable[..., "subprocess.CompletedProcess"]


class WifiError(Exception):
    """A tool failed; str() is its own error text."""


def windows_profile_xml(ssid: str, password: str) -> str:
    """A WPA2-PSK profile that never connects by itself: the laptop joins only when asked."""
    ssid, password = escape(ssid), escape(password)
    return (
        '<?xml version="1.0"?>\n'
        '<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">\n'
        f"  <name>{ssid}</name>\n"
        f"  <SSIDConfig><SSID><name>{ssid}</name></SSID></SSIDConfig>\n"
        "  <connectionType>ESS</connectionType>\n"
        "  <connectionMode>manual</connectionMode>\n"
        "  <MSM><security>\n"
        "    <authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption>"
        "<useOneX>false</useOneX></authEncryption>\n"
        "    <sharedKey><keyType>passphrase</keyType><protected>false</protected>"
        f"<keyMaterial>{password}</keyMaterial></sharedKey>\n"
        "  </security></MSM>\n"
        "</WLANProfile>\n")


def windows_commands(ssid: str, profile: Path) -> List[List[str]]:
    return [["netsh", "wlan", "add", "profile", f"filename={profile}", "user=current"],
            ["netsh", "wlan", "connect", f"name={ssid}", f"ssid={ssid}"]]


def mac_list_ports_command() -> List[str]:
    return ["networksetup", "-listallhardwareports"]


def mac_join_command(device: str, ssid: str, password: str) -> List[str]:
    return ["networksetup", "-setairportnetwork", device, ssid, password]


def mac_wifi_device(listing: str) -> str:
    """The BSD device (en0) of the Wi-Fi port in `networksetup -listallhardwareports` output."""
    port = ""
    for line in listing.splitlines():
        name, _, value = line.partition(":")
        if name.strip() == "Hardware Port":
            port = value.strip()
        if name.strip() == "Device" and port in MAC_WIFI_PORTS:
            return value.strip()
    raise WifiError("no Wi-Fi adapter found")


def _output(run: Run, command: List[str], quiet: bool = False) -> str:
    """Runs one command; raises WifiError with the tool's text on failure. quiet: the tool prints
    only when it fails (networksetup exits 0 either way), so any output is the failure."""
    try:
        done = run(command, capture_output=True, text=True, timeout=COMMAND_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError) as error:
        raise WifiError(str(error) or type(error).__name__) from None
    text = ((done.stdout or "") + (done.stderr or "")).strip()
    if done.returncode != 0 or (quiet and text):
        raise WifiError(text or f"{command[0]} exited with {done.returncode}")
    return text


def _join_windows(ssid: str, password: str, run: Run) -> None:
    # The profile holds the password in plain text: it exists in a temporary folder only while netsh reads it.
    with tempfile.TemporaryDirectory() as folder:
        profile = Path(folder) / "profile.xml"
        profile.write_text(windows_profile_xml(ssid, password), encoding="utf-8")
        for command in windows_commands(ssid, profile):
            _output(run, command)


def _join_macos(ssid: str, password: str, run: Run) -> None:
    device = mac_wifi_device(_output(run, mac_list_ports_command()))
    _output(run, mac_join_command(device, ssid, password), quiet=True)


JOINERS: Dict[str, Callable[[str, str, Run], None]] = {"win32": _join_windows, "darwin": _join_macos}


class WifiJoiner:
    """Runs a join on a worker thread; status() is what the UI shows."""

    def __init__(self, platform: str = sys.platform, run: Run = subprocess.run) -> None:
        self._join = JOINERS.get(platform)
        self._run = run
        self._lock = threading.Lock()
        self._status = WifiStatus()

    def status(self) -> WifiStatus:
        with self._lock:
            return self._status

    def join(self, ssid: str = SSID, password: str = PASSWORD) -> None:
        """Starts joining; does nothing while a join is running."""
        with self._lock:
            if self._status.state == JOINING:
                return
            if self._join is None:
                self._status = WifiStatus(UNSUPPORTED)
                return
            self._status = WifiStatus(JOINING)
            threading.Thread(target=self._work, args=(ssid, password), name="camera-wifi", daemon=True).start()

    def _work(self, ssid: str, password: str) -> None:
        try:
            self._join(ssid, password, self._run)
            result = WifiStatus(JOINED)
        except (WifiError, OSError) as error:  # OSError: the temporary profile could not be written
            result = WifiStatus(FAILED, str(error))
        with self._lock:
            self._status = result
