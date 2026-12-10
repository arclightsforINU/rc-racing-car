import pytest

from carlink import ports


@pytest.mark.parametrize("vid, device, description, hwid, kind", [
    (0x2341, "/dev/cu.usbmodem1101", "Arduino Uno", "USB VID:PID=2341:0043", "arduino"),
    (0x1A86, "COM3", "USB-SERIAL CH340 (COM3)", "USB VID:PID=1A86:7523", "arduino"),
    (None, "COM5", "Standard Serial over Bluetooth link (COM5)",
     r"BTHENUM\{00001101-0000-1000-8000-00805F9B34FB}_LOCALMFG&0000\7&2A3B4C5D&0&98D331FB1234_C00000000", "bluetooth"),
    (None, "/dev/cu.HC-06", "n/a", "n/a", "bluetooth"),
    (None, "/dev/cu.Bluetooth-Incoming-Port", "n/a", "n/a", "bluetooth"),
    (None, "/dev/cu.debug-console", "n/a", "n/a", "other"),
    (None, "COM1", "Intel AMT", "PCI", "other"),
])
def test_the_kind_says_how_the_car_is_reached(vid, device, description, hwid, kind):
    assert ports.describe(device, description, vid, hwid)["kind"] == kind


@pytest.mark.parametrize("device, hwid, not_car", [
    ("COM4", r"BTHENUM\{00001101-0000-1000-8000-00805F9B34FB}_LOCALMFG&0000\7&2A3B4C5D&0&000000000000_00000004", True),
    ("COM5", r"BTHENUM\{00001101-0000-1000-8000-00805F9B34FB}_LOCALMFG&0000\7&2A3B4C5D&0&98D331FB1234_C00000000", False),
    ("/dev/cu.Bluetooth-Incoming-Port", "n/a", True),
    ("/dev/cu.HC-06", "n/a", False),
    ("/dev/cu.usbmodem1101", "USB VID:PID=2341:0043", False),
])
def test_the_incoming_bluetooth_port_is_marked_as_not_the_car(device, hwid, not_car):
    assert ports.describe(device, "", None, hwid)["notCar"] is not_car
