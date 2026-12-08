import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from carcam import PASSWORD, SSID, WifiJoiner
from carcam.snapshot import FAILED, JOINED, JOINING, UNSUPPORTED
from carcam.wifi import (JOINERS, WifiError, mac_join_command, mac_list_ports_command, mac_wifi_device,
                         windows_commands, windows_profile_xml)
from helpers import wait_for

PORTS = """
Hardware Port: Thunderbolt Bridge
Device: bridge0
Ethernet Address: N/A

Hardware Port: Wi-Fi
Device: en0
Ethernet Address: aa:bb:cc:dd:ee:ff

Hardware Port: Ethernet Adapter (en4)
Device: en4
Ethernet Address: 11:22:33:44:55:66
"""


class Runner:
    """A subprocess.run double: answers per program, records every command."""

    def __init__(self, answers=None):
        self.calls = []
        self.answers = answers or {}
        self.profile_text = None

    def __call__(self, command, **options):
        self.calls.append(command)
        if command[0] == "netsh" and command[2] == "add":
            self.profile_text = Path(command[4].removeprefix("filename=")).read_text(encoding="utf-8")
            self.profile_path = Path(command[4].removeprefix("filename="))
        code, out = self.answers.get(command[1] if command[0] == "networksetup" else " ".join(command[:3]), (0, ""))
        return subprocess.CompletedProcess(command, code, out, "")


def test_the_windows_profile_is_wpa2_psk_and_never_auto_connects():
    root = ET.fromstring(windows_profile_xml(SSID, PASSWORD))
    ns = {"w": "http://www.microsoft.com/networking/WLAN/profile/v1"}
    assert root.find("w:name", ns).text == SSID
    assert root.find("w:SSIDConfig/w:SSID/w:name", ns).text == SSID
    assert root.find("w:connectionMode", ns).text == "manual"
    assert root.find("w:MSM/w:security/w:authEncryption/w:authentication", ns).text == "WPA2PSK"
    assert root.find("w:MSM/w:security/w:authEncryption/w:encryption", ns).text == "AES"
    key = root.find("w:MSM/w:security/w:sharedKey", ns)
    assert key.find("w:keyType", ns).text == "passphrase" and key.find("w:keyMaterial", ns).text == PASSWORD
    assert key.find("w:protected", ns).text == "false"


def test_the_windows_profile_escapes_xml_in_names_and_passwords():
    root = ET.fromstring(windows_profile_xml("A&B <x>", 'p"w&<'))
    ns = {"w": "http://www.microsoft.com/networking/WLAN/profile/v1"}
    assert root.find("w:name", ns).text == "A&B <x>"
    assert root.find("w:MSM/w:security/w:sharedKey/w:keyMaterial", ns).text == 'p"w&<'


def test_the_windows_commands_add_the_profile_then_connect():
    assert windows_commands("RC-CAM", Path("C:/tmp/p.xml")) == [
        ["netsh", "wlan", "add", "profile", f"filename={Path('C:/tmp/p.xml')}", "user=current"],
        ["netsh", "wlan", "connect", "name=RC-CAM", "ssid=RC-CAM"]]


def test_the_mac_commands():
    assert mac_list_ports_command() == ["networksetup", "-listallhardwareports"]
    assert mac_join_command("en0", "RC-CAM", "rccar1234") == ["networksetup", "-setairportnetwork", "en0", "RC-CAM", "rccar1234"]


def test_the_wifi_device_is_found_by_its_hardware_port():
    assert mac_wifi_device(PORTS) == "en0"
    assert mac_wifi_device(PORTS.replace("Wi-Fi", "AirPort")) == "en0"
    assert mac_wifi_device("Hardware Port: Wi-Fi\nDevice: en7\n") == "en7"
    with pytest.raises(WifiError):
        mac_wifi_device("Hardware Port: Ethernet\nDevice: en4\n")


def test_windows_runs_both_commands_and_leaves_no_profile_behind():
    run = Runner()
    JOINERS["win32"](SSID, PASSWORD, run)
    assert [c[:3] for c in run.calls] == [["netsh", "wlan", "add"], ["netsh", "wlan", "connect"]]
    assert PASSWORD in run.profile_text
    assert not run.profile_path.exists()


def test_windows_reports_the_tools_error_text():
    run = Runner({"netsh wlan connect": (1, "The network is not available")})
    with pytest.raises(WifiError, match="not available"):
        JOINERS["win32"](SSID, PASSWORD, run)


def test_macos_finds_the_device_then_joins_with_it():
    run = Runner({"-listallhardwareports": (0, PORTS)})
    JOINERS["darwin"](SSID, PASSWORD, run)
    assert run.calls[-1] == ["networksetup", "-setairportnetwork", "en0", SSID, PASSWORD]


def test_macos_treats_any_output_of_the_join_as_a_failure():
    # networksetup exits 0 and prints only when it fails.
    run = Runner({"-listallhardwareports": (0, PORTS), "-setairportnetwork": (0, "Could not find network RC-CAM.")})
    with pytest.raises(WifiError, match="Could not find network"):
        JOINERS["darwin"](SSID, PASSWORD, run)


def test_a_missing_tool_is_a_wifi_error():
    def missing(command, **options):
        raise FileNotFoundError("networksetup")
    with pytest.raises(WifiError, match="networksetup"):
        JOINERS["darwin"](SSID, PASSWORD, missing)


def test_the_joiner_runs_off_the_calling_thread_and_reports_success():
    import threading
    release = threading.Event()
    calls = []

    def slow(command, **options):
        calls.append(threading.current_thread())
        release.wait(2)
        return subprocess.CompletedProcess(command, 0, PORTS if "listallhardwareports" in command[1] else "", "")

    joiner = WifiJoiner("darwin", slow)
    joiner.join()
    assert joiner.status().state == JOINING
    joiner.join()                              # ignored while one runs
    release.set()
    assert wait_for(lambda: joiner.status().state == JOINED)
    assert all(thread is not threading.current_thread() for thread in calls) and len(calls) == 2


def test_the_joiner_reports_a_failure_with_the_tools_text():
    joiner = WifiJoiner("win32", Runner({"netsh wlan add": (1, "Access is denied")}))
    joiner.join()
    assert wait_for(lambda: joiner.status().state == FAILED)
    assert "Access is denied" in joiner.status().detail


def test_a_system_without_a_join_command_says_so():
    joiner = WifiJoiner("linux", Runner())
    joiner.join()
    assert joiner.status().state == UNSUPPORTED
