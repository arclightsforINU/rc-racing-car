"""A fake car on the other end of a pty pair talks to the real Cockpit over a real pyserial port."""
import os
import sys
import threading
import time

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX pty")


from carlink import views
from carlink.car_state import Gear, Limit, Status
from carlink.cockpit import Cockpit
from helpers import status_frame, wait_for
from test_sound import Recorder
from wheel import WheelDevice, WheelInput, WheelReading

pty = pytest.importorskip("pty")


class FakeWheel:
    label = "fake"

    def __init__(self, reading):
        self.reading = reading

    def devices(self):
        return [WheelDevice(1, "T98")]

    def read(self, device_id):
        return self.reading

    def problem(self):
        return ""

    def close(self):
        pass


class FakeCar(threading.Thread):
    """Sends a status frame every 50 ms from `fields` and records the PC frames it receives."""

    def __init__(self, master):
        super().__init__(daemon=True)
        self.master = master
        self.fields = {}
        self.silent = False
        self.stop = threading.Event()
        self.received = bytearray()
        self.seq = 0

    def run(self):
        next_send = time.monotonic()
        while not self.stop.is_set():
            self.received += self._read()
            if time.monotonic() >= next_send:
                next_send += 0.05
                if not self.silent:
                    self.seq = (self.seq + 1) % 256
                    os.write(self.master, status_frame(seq=self.seq, **self.fields))
            time.sleep(0.002)

    def _read(self):
        import select
        if not select.select([self.master], [], [], 0)[0]:
            return b""
        return os.read(self.master, 4096)

    def pc_frames(self):
        """Complete control frames; the pty may echo stray bytes before pyserial makes it raw."""
        data, frames, i = bytes(self.received), [], 0
        while i + 14 <= len(data):
            if data[i:i + 2] == b"\xAA\x55" and data[i + 12:i + 14] == b"\x55\xAA":
                frames.append(data[i:i + 14])
                i += 14
            else:
                i += 1
        return frames


def test_fake_car_drives_link_views_alerts_and_sound(tmp_path):
    master, slave = pty.openpty()
    device = os.ttyname(slave)
    audio = Recorder()
    # The pedal starts released, or the car side would hold the accel at 0.
    wheel = FakeWheel(WheelReading(0x8000, 0, 0, 0, 0xFFFF))
    cockpit = Cockpit(WheelInput(wheel), audio, "", tmp_path / "settings.json", tmp_path / "logs")
    car = FakeCar(master)
    try:
        cockpit.add_user("Ada", "admin", 0, "1234")
        cockpit.set_setting("port", device)
        cockpit.connect()
        car.start()
        cockpit.tick()
        wheel.reading = WheelReading(32768, 1000, 2000, 0, 0xFFFF)
        tick = cockpit.tick

        assert wait_for(lambda: tick().state is not None)
        assert views.car_map(tick())["speedCmS"] is None

        car.fields = dict(status=int(Status.IGNITION), gear=1, detail=0x35)
        assert wait_for(lambda: tick().state.status & Status.IGNITION)
        assert audio.named("play")[-2:] == ["ready", "motor_start"] and audio.drive[0] == "electric"
        assert views.car_map(tick())["limit"] == Limit.PARK.name.lower()

        car.fields = dict(status=int(Status.IGNITION | Status.REVERSE_LIGHT | Status.LEFT),
                          gear=0, rear=60, output=-20)
        assert wait_for(lambda: tick().state.gear == Gear.R)
        assert views.car_map(tick())["rearCm"] == 60
        assert wait_for(lambda: tick() and "rear_beep_fast" in audio.named("play"))
        assert {"shift", "reverse", "turn_tick"} <= set(audio.named("play"))

        car.fields = dict(status=int(Status.IGNITION | Status.REVERSE_LIGHT), gear=0, rear=12)
        assert wait_for(lambda: tick() and "rear_tone" in audio.named("start"))
        assert wait_for(lambda: [a.key for a in tick().alerts] == ["rear_stop"])

        car.silent = True
        audio.clear()
        assert wait_for(lambda: tick().link.no_response)
        assert "no_response.other" in [a.key for a in tick().alerts]
        assert "alert" in audio.named("play")
        assert views.link_map(tick(), None, "", 0.0)["quality"] == 0

        car.silent = False
        assert wait_for(lambda: not tick().link.no_response)
    finally:
        cockpit.close()
        car.stop.set()
        os.close(master)
        os.close(slave)

    frames = car.pc_frames()
    assert len(frames) > 20
    values = (32768, 1000, 2000, 0, 0xFFFF)
    assert frames[-1] == b"\xAA\x55" + b"".join(v.to_bytes(2, "little") for v in values) + b"\x55\xAA"
    assert len(list((tmp_path / "logs").glob("run_*.csv"))) == 1
