"""Renders the real app with a scripted car and wheel, page by page, to PNG files.

    python tools/screenshots.py OUT_DIR [--scene NAME ...] [--page KEY ...] [--size 1280x800] [--light]

Everything below the window is the real program: Cockpit, Link (fed by a fake serial port that
sends status frames every 50 ms), alerts, trips, replay, users. Only the wheel and the port are
fakes, so a picture shows what the same car state looks like on screen. Scenes: see SCENES.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta
from types import MappingProxyType
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "app"), str(ROOT / "tests")]

from bench_car import BenchCar  # noqa: E402
from camera_helpers import FakeCamera, encode_jpeg, live_snapshot, road_scene  # noqa: E402
from helpers import status_frame  # noqa: E402  (tests/helpers.py encodes frames independently)

from carcam import Recorder  # noqa: E402
from carcam.snapshot import CameraSnapshot, WifiStatus  # noqa: E402
from carlink.car_state import Gear, HeadlightMode, Limit, Status  # noqa: E402
from carlink.logger import CsvLogger  # noqa: E402
from carlink.protocol import decode_status  # noqa: E402
from carlink.sound import NullAudio  # noqa: E402
from wheel import WheelDevice, WheelInput, WheelReading  # noqa: E402

ON = Status.IGNITION
PIN = "2580"


def detail(limit: Limit, light: HeadlightMode) -> int:
    return int(limit) | int(light) << 4


def reading(steer=0x8000, brake=0, accel=0, buttons=0, dpad=0xFFFF) -> WheelReading:
    return WheelReading(steer, brake, accel, buttons, dpad)


# car: status_frame fields (None = the car is silent); wheel: what the wheel reads (None = no wheel);
# session: "admin" signed in, "guest", "locked" (users exist, nobody signed in), "first_run".
IDLE_FACE, TURN_FACE, BACK_FACE = 6, 5, 3   # the car's LCD face rules (rc_car/face.cpp priority numbers)


SCENES = {
    "parked": dict(session="admin", wheel=reading(),
                   car=dict(gear=int(Gear.P), status=0, detail=detail(Limit.IGNITION_OFF, HeadlightMode.AUTO),
                            rear=142, run_time=0)),
    "driving": dict(session="admin", wheel=reading(steer=0x6400, accel=0x5800, buttons=0),
                    car=dict(gear=int(Gear.SECOND), face=TURN_FACE, status=int(ON | Status.HEADLIGHT | Status.LEFT), output=31,
                             steering=-14, wiper=1, detail=detail(Limit.GEAR, HeadlightMode.AUTO), rear=96,
                             run_time=318)),
    # The potentiometer at 60 %: max output 60, second gear 71 % of it, 42 (byte 6 bits 2-7: 2 % steps + 1).
    "pot_limited": dict(session="admin", wheel=reading(steer=0x8000, accel=0xFFFF, buttons=0),
                        car=dict(gear=int(Gear.SECOND), face=IDLE_FACE, status=int(ON), output=42, steering=0,
                                 wiper=(60 // 2 + 1) << 2, detail=detail(Limit.POT, HeadlightMode.AUTO), rear=0xFFFF,
                                 run_time=95)),
    "high_beam": dict(session="admin", wheel=reading(steer=0x8000, accel=0x6000, dpad=0),
                      car=dict(gear=int(Gear.THIRD), face=IDLE_FACE, status=int(ON | Status.HEADLIGHT | Status.HIGH_BEAM),
                               output=44, steering=0, detail=detail(Limit.GEAR, HeadlightMode.ON), rear=0xFFFF,
                               run_time=402)),
    "reverse": dict(session="admin", wheel=reading(brake=0x2000),
                    car=dict(gear=int(Gear.R), face=BACK_FACE, status=int(ON | Status.REVERSE_LIGHT | Status.BRAKE_LIGHT), output=-12,
                             steering=6, detail=detail(Limit.GEAR, HeadlightMode.OFF), rear=24, run_time=402)),
    "warning": dict(session="admin", wheel=reading(),
                    car=dict(gear=int(Gear.FIRST), status=int(ON | Status.TIME_WARNING | Status.TIME_STOP | Status.HAZARD),
                             output=0, detail=detail(Limit.TIME_STOP, HeadlightMode.ON), rear=80, run_time=600)),
    "silent": dict(session="admin", wheel=reading(), car=None),
    "offline": dict(session="admin", wheel=None, car=None, connect=False),
    "guest": dict(session="guest", wheel=reading(accel=0x8000),
                  car=dict(gear=int(Gear.P), status=int(ON), detail=detail(Limit.PARK, HeadlightMode.AUTO), rear=150)),
    "replay": dict(session="admin", wheel=reading(), car=None, connect=False, replay=True),
    "camera": dict(session="admin", wheel=reading(steer=0x6400, accel=0x5800),
                   car=dict(gear=int(Gear.SECOND), face=TURN_FACE, status=int(ON | Status.HEADLIGHT), output=31, steering=-14,
                            detail=detail(Limit.GEAR, HeadlightMode.AUTO), rear=96, run_time=318),
                   camera=dict(state="live", recording=True)),
    "camera_reverse": dict(session="admin", wheel=reading(brake=0x2000),
                           car=dict(gear=int(Gear.R), face=BACK_FACE, status=int(ON | Status.REVERSE_LIGHT | Status.BRAKE_LIGHT),
                                    output=-12, steering=6, detail=detail(Limit.GEAR, HeadlightMode.OFF), rear=24,
                                    run_time=402),
                           camera=dict(state="live", recording=True)),
    "camera_lost": dict(session="admin", wheel=reading(), car=None, connect=False,
                        camera=dict(state="lost", error="the camera closed the stream", age_ms=6400)),
    "camera_error": dict(session="admin", wheel=reading(), car=None, connect=False,
                         camera=dict(state="error", error="[Errno 61] Connection refused",
                                     wifi=WifiStatus("failed", "Could not find network RC-CAM."))),
    "camera_connecting": dict(session="admin", wheel=reading(), car=None, connect=False,
                              camera=dict(state="connecting")),
    "locked": dict(session="locked", wheel=reading(), car=None, connect=False),
    "first_run": dict(session="first_run", wheel=reading(), car=None, connect=False),
}
PAGES = ("drive", "car", "wheel", "connect", "diagnostics", "camera", "logs", "settings")
GATE_SESSIONS = {"locked", "first_run"}


# ---------- circuit check: a car that answers test frames, and what a person does with the wizard ----------

PARKED = dict(gear=int(Gear.P), status=0, detail=detail(Limit.IGNITION_OFF, HeadlightMode.AUTO), rear=142, run_time=0)
IGNITION_ON = dict(PARKED, status=int(ON), detail=detail(Limit.PARK, HeadlightMode.AUTO))


def sense_working(t: float) -> dict:
    """A pot swept end to end every 3 s, a steady light, a hand 18 cm from the rear sonar."""
    pot = round(max(0, min(1023, 511 + 520 * math.sin(2 * math.pi * t / 3))))
    return dict(pot=pot, light=600, rear=18, front="x", pulses="x")


def sense_dead_sonar(t: float) -> dict:
    return dict(sense_working(t), rear=None)


# Actions: ("open",) ("start",) ("answer", a) ("confirm",) ("wait", seconds) ("judge",) and
# ("to", step, {step: answer}): answers yes (or what is given), skips sensors and the ESC, until `step` is on screen;
# step "results" runs the whole check.
def circuit_scene(*script, sense=sense_working, status=PARKED, **bench) -> dict:
    return dict(session="admin", wheel=reading(), car=status, bench=dict(sense=sense, **bench), circuit=script,
                pages=("diagnostics",))


CIRCUIT_SCENES = {
    "circuit-intro": circuit_scene(("open",)),
    "circuit-blocked": circuit_scene(("open",), status=IGNITION_ON),
    "circuit-lamp": circuit_scene(("open",), ("start",), ("to", "headlight"), ("wait", 0.3)),
    "circuit-tail": circuit_scene(("open",), ("start",), ("to", "tail")),
    "circuit-steer": circuit_scene(("open",), ("start",), ("to", "steer")),
    "circuit-wiper": circuit_scene(("open",), ("start",), ("to", "wiper")),
    "circuit-pot": circuit_scene(("open",), ("start",), ("to", "pot"), ("wait", 1.0)),
    "circuit-light": circuit_scene(("open",), ("start",), ("to", "light"), ("wait", 2.2)),
    "circuit-sonar": circuit_scene(("open",), ("start",), ("to", "rear_sonar"), ("wait", 0.8), sense=sense_dead_sonar),
    "circuit-lift": circuit_scene(("open",), ("start",), ("to", "esc")),
    "circuit-esc": circuit_scene(("open",), ("start",), ("to", "esc"), ("confirm",), ("wait", 0.6)),
    "circuit-fail-lamp": circuit_scene(("open",), ("start",), ("to", "headlight"), ("answer", "no")),
    "circuit-fail-steer": circuit_scene(("open",), ("start",), ("to", "steer"), ("answer", "reversed")),
    "circuit-fail-sonar": circuit_scene(("open",), ("start",), ("to", "rear_sonar"), ("wait", 0.5), ("judge",),
                                        sense=sense_dead_sonar),
    "circuit-refused": circuit_scene(("open",), ("start",), ("wait", 0.8), refusal="gear"),
    "circuit-no-ack": circuit_scene(("open",), ("start",), ("wait", 2.2), answers=False),
    "circuit-results": circuit_scene(("open",), ("start",), ("to", "results", {"headlight": "no", "buzzer": "no",
                                                                               "steer": "reversed"}),
                                     sense=sense_dead_sonar),
}


def play(script, bridge, settle) -> None:
    """Does what a person does in the circuit check wizard, one action at a time (see CIRCUIT_SCENES)."""
    for action in script:
        name, *args = action
        {"open": lambda: bridge.circuitOpen(), "start": lambda: bridge.circuitStart(),
         "judge": lambda: bridge.circuitJudge(), "confirm": lambda: bridge.circuitConfirm(),
         "wait": lambda s: settle(int(s * 1000)), "answer": lambda a: bridge.circuitAnswer(a),
         "to": lambda step, answers=None: pass_through(bridge, settle, step, answers or {})}[name](*args)
        settle(150)


def pass_through(bridge, settle, target: str, answers: dict) -> None:
    for _ in range(600):
        view = bridge.circuit
        step, phase = view["step"], view["phase"]
        if phase == "results" or (step == target and phase in ("ask", "sense", "confirm", "failed")):
            return
        if phase == "ask":
            bridge.circuitAnswer(answers.get(step, "yes"))
        elif phase == "sense" or phase == "confirm":
            bridge.circuitSkip()
        elif phase == "failed":
            bridge.circuitNext()
        settle(60)
    raise RuntimeError(f"the check did not reach {target}: {bridge.circuit['phase']}")


class SceneWheel:
    label = "scripted"

    def __init__(self, value):
        self.value = value

    def devices(self):
        return [WheelDevice(1, "Thrustmaster T98")] if self.value else []

    def read(self, device_id):
        return self.value

    def problem(self):
        return ""

    def close(self):
        pass


class ScenePort:
    """Answers like the car: one status frame from `fields` every 50 ms, sequence counting up."""

    def __init__(self, fields):
        self.fields = fields
        self.seq = 0
        self.next_at = 0.0
        self.pending = b""

    def read(self, count):
        now = time.monotonic()
        if self.fields is not None and now >= self.next_at:
            self.next_at = now + 0.05
            self.seq = (self.seq + 1) % 256
            self.pending += status_frame(seq=self.seq, **{"face": IDLE_FACE, **self.fields})
        if not self.pending:
            time.sleep(0.005)
        data, self.pending = self.pending[:count], self.pending[count:]
        return data

    def write(self, data):
        return len(data)

    def close(self):
        pass


def camera_snapshot(spec: dict) -> CameraSnapshot:
    """What the scripted camera reports: a live road picture, or a state without one."""
    spec = dict(spec)
    wifi = spec.pop("wifi", WifiStatus())
    if spec["state"] != "live":
        return CameraSnapshot(wifi=wifi, **spec)
    settings = MappingProxyType(dict(framesize=10, quality=12, brightness=1, hmirror=0, vflip=0, led_intensity=0))
    return live_snapshot(settings=settings, wifi=wifi, **spec)


def write_demo_run(log_dir: Path) -> Path:
    """A 40 s run: start in P, drive in 1 and 2, back up towards a wall, stop, with a camera video
    (2 frames a second of a road) recorded next to it.

    The logger stamps rows with its clock, so a fixed 20 Hz clock stands in for the real one;
    with the real clock the 800 rows would all fall within a second.
    """
    start = datetime(2026, 12, 7, 14, 32, 5)
    clock = (start + timedelta(seconds=i / 20) for i in range(800))
    logger = CsvLogger(log_dir, now=lambda: next(clock))
    video = Recorder(log_dir / f"run_{start:%Y%m%d_%H%M%S}")
    seq = 0
    for i in range(800):
        t = i / 20
        if i % 10 == 0:
            video.add(encode_jpeg(road_scene(phase=t * 3)), start + timedelta(seconds=t))
        gear, status, output, rear = Gear.P, ON, 0, 150
        if 4 <= t < 18:
            gear, output = Gear.FIRST, min(24, int((t - 4) * 6))
        elif 18 <= t < 28:
            gear, output, status = Gear.SECOND, 33, ON | Status.HEADLIGHT
        elif 28 <= t < 38:
            gear, output, status = Gear.R, -10, ON | Status.REVERSE_LIGHT
            rear = max(12, int(150 - (t - 28) * 16))
        seq = (seq + 1) % 256
        frame = status_frame(seq=seq, gear=int(gear), status=int(status), output=output, rear=rear,
                             steering=int(20 * __import__("math").sin(t / 3)), run_time=int(t),
                             detail=detail(Limit.GEAR, HeadlightMode.AUTO))
        logger.write(decode_status(frame), (0x8000, 0, 0, 0, 0xFFFF))
    path = logger.path
    logger.close()
    video.close()
    return path


def build_cockpit(scene: dict, work: Path):
    from carlink.cockpit import Cockpit
    port = BenchCar(status={"face": IDLE_FACE, **scene["car"]}, **scene["bench"]) if "bench" in scene \
        else ScenePort(scene["car"])
    camera = FakeCamera(camera_snapshot(scene["camera"]) if "camera" in scene else CameraSnapshot())
    cockpit = Cockpit(WheelInput(SceneWheel(scene["wheel"])), NullAudio(), "", work / "settings.json",
                      work / "logs", open_port=lambda device: port, users_path=work / "users.json",
                      camera_factory=lambda: camera, photo_dir=work / "photos")
    # Configuration is admin-only: set it before anyone signs in (the first-run state allows it).
    cockpit.set_setting("port", "COM5")
    cockpit.set_setting("camera", "camera" in scene)
    session = scene["session"]
    if session != "first_run":
        cockpit.add_user("Jinseong", "admin", 0, PIN)
        cockpit.sign_out()
        cockpit.sign_in_pin(cockpit.users[0].id, PIN)
        cockpit.add_user("Minji", "driver", 2, PIN)
        cockpit.add_user("Hyun", "driver", 4, PIN)
    {"guest": cockpit.sign_in_guest, "locked": cockpit.sign_out}.get(session, lambda: None)()
    if scene.get("replay"):
        run = cockpit.open_run(write_demo_run(work / "logs"))
        cockpit.seek(run.duration_s * 0.78)
    elif scene.get("connect", True):
        cockpit.connect()
    return cockpit


def run_scene(name: str, pages, out: Path, size, light: bool, language: str = "ko") -> None:
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtGui import QGuiApplication

    import main as app_main

    app = QGuiApplication.instance()
    scene = {**SCENES, **CIRCUIT_SCENES}[name]
    pages = scene.get("pages", pages)
    with tempfile.TemporaryDirectory() as tmp:
        cockpit = build_cockpit(scene, Path(tmp))
        cockpit.set_setting("language", language)
        if light:
            cockpit.set_setting("theme", "light")
        engine, bridge = app_main.build(cockpit, app)
        window = engine.rootObjects()[0]
        window.resize(*size)
        bridge.start()

        def settle(ms: int) -> None:
            loop = QEventLoop()
            QTimer.singleShot(ms, loop.quit)
            loop.exec()

        settle(900)
        targets = ["gate"] if scene["session"] in GATE_SESSIONS else pages
        for page in targets:
            if page != "gate":
                window.setProperty("page", PAGES.index(page))
            settle(600)
            play(scene.get("circuit", ()), bridge, settle)
            path = out / f"{name}-{page}{'-light' if light else ''}{'' if language == 'ko' else '-' + language}.png"
            window.grabWindow().save(str(path))
            print(path)
        bridge.close()
        engine.deleteLater()
        settle(50)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--scene", nargs="*", default=list(SCENES))
    parser.add_argument("--page", nargs="*", default=list(PAGES))
    parser.add_argument("--size", default="1280x800")
    parser.add_argument("--light", action="store_true")
    parser.add_argument("--language", default="ko", choices=("ko", "en"))
    parser.add_argument("--show", action="store_true", help="use the real display instead of offscreen")
    args = parser.parse_args()
    if not args.show:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQuickControls2 import QQuickStyle

    import main as app_main

    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(sys.argv)
    app_main.load_fonts()
    args.out.mkdir(parents=True, exist_ok=True)
    size = tuple(int(v) for v in args.size.split("x"))
    for name in args.scene:
        run_scene(name, args.page, args.out, size, args.light, args.language)
    del app


if __name__ == "__main__":
    main()
