"""A fake car on the other end of a pty pair talks to the real Session over a real pyserial port."""
import os
import sys
import threading
import time

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX pty")

import serial

from carlink import dashboard
from carlink.car_state import Gear, Status
from carlink.protocol import NEUTRAL_CONTROLS
from carlink.session import Session
from helpers import status_frame, wait_for
from test_sound import Recorder

pty = pytest.importorskip("pty")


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


def test_fake_car_drives_link_state_dashboard_and_sound(tmp_path):
    master, slave = pty.openpty()
    device = os.ttyname(slave)
    audio = Recorder()
    session = Session(audio, "", tmp_path)
    car = FakeCar(master)
    values = (32768, 1000, 2000, 0, 0xFFFF)
    try:
        session.connect(device, 115200, 0.02)
        car.start()
        session.update(NEUTRAL_CONTROLS)   # the pedal starts released, or the accel would be held at 0

        def tick():
            return session.update(values)

        assert wait_for(lambda: tick().live_state is not None)
        view = dashboard.build_view(tick(), "en")
        assert {f.key: f.text for f in (view.hero, *view.tiles)}["speed"] == "-"

        car.fields = dict(status=int(Status.IGNITION), gear=1)
        assert wait_for(lambda: tick().live_state.status & Status.IGNITION)
        assert "ignition" in audio.named("play") and audio.named("start")[:3] == [
            "engine_low", "engine_mid", "engine_high"]

        car.fields = dict(status=int(Status.IGNITION | Status.REVERSE_LIGHT | Status.LEFT),
                          gear=0, rear=60, output=-20)
        assert wait_for(lambda: tick().live_state.gear == Gear.R)
        view = dashboard.build_view(tick(), "en")
        assert (view.hero.key, view.hero.text) == ("rear", "60 cm")
        assert wait_for(lambda: tick() and "rear_beep_3" in audio.named("play"))
        assert "shift" in audio.named("play") and "turn_tick" in audio.named("play")

        car.fields = dict(status=int(Status.IGNITION | Status.REVERSE_LIGHT), gear=0, rear=12)
        assert wait_for(lambda: tick() and "rear_tone" in audio.named("start"))

        car.silent = True
        audio.clear()
        assert wait_for(lambda: tick().no_response)
        assert audio.named("play") == ["alert"]
        assert dashboard.build_view(tick(), "en").banner == "No response from car"

        car.silent = False
        assert wait_for(lambda: not tick().no_response)
    finally:
        session.close()
        car.stop.set()
        os.close(master)
        os.close(slave)

    frames = car.pc_frames()
    assert len(frames) > 20
    assert frames[-1] == b"\xAA\x55" + b"".join(v.to_bytes(2, "little") for v in values) + b"\x55\xAA"
    assert len(list(tmp_path.glob("run_*.csv"))) == 1
