"""The whole program without a toolkit: wheel, link, sound, run log, alerts, trips and replay.

The UI calls tick() on a timer and draws the Frame it returns; user actions are methods. Nothing
here imports Qt, so every behaviour is testable with pytest.
"""
from __future__ import annotations

import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Tuple

from carcam import CameraLike, CameraService, CameraSnapshot, FrameReader, default_photo_dir, save_photo
from carcam.snapshot import NO_VIDEO, SHOWN
from wheel import WheelInput, WheelReading

from . import settings as settings_store
from . import users as users_store
from .alerts import Active, AlertInput, AlertTracker, Event
from .car_state import CarState, Gear, Limit, Status
from .circuit import CircuitCheck, Environment
from .faults import fault_key, link_fault
from .lcd_text import lcd_name
from .link import Link, LinkSnapshot, open_serial
from .logger import CsvLogger, default_log_dir
from .ports import port_kind
from .protocol import ACCEL_FIELD, BUTTONS_FIELD, NEUTRAL_CONTROLS, Cue
from .replay import Player, Run, read_run
from .sound import Audio, SoundPlanner
from .speed_watch import SpeedWatch
from .trip import TripStats, TripSummary, summarize
from .users import PinResult, Role, User

TICK_S = 0.02
HORN_BUTTON = 6
VIEW_BUTTON = 7
INFO_BUTTON = 8   # cycles the Drive screen's info view
PREVIOUS_PAGE_BUTTON = 9
NEXT_PAGE_BUTTON = 10
DISMISS_BUTTON = 11   # closes the alert on the banner, as its close button does
MUTE_BUTTON = 12      # the drive and touch sounds; alerts and session sounds still play, as in a car


def button_mask(number: int) -> int:
    """Wheel button numbers are 1-based; button n is bit n-1 of the buttons value."""
    return 1 << (number - 1)


# Guidance shown under the gauges: the first hint whose rule holds. Each restates a car rule
# (software/rc_car/drive.cpp) for the situation the driver is in; none guesses at a cause.
HINTS: Tuple[Tuple[str, Callable[[CarState, Tuple[int, ...]], bool]], ...] = (
    ("hint_arming", lambda s, c: s.limit == Limit.ARMING),
    ("hint_start", lambda s, c: Status.IGNITION not in s.status and s.gear == Gear.P),
    ("hint_time_stop", lambda s, c: Status.TIME_STOP in s.status),
    ("hint_release_accel", lambda s, c: s.limit == Limit.THROTTLE_HELD),
    ("hint_select_gear", lambda s, c: s.limit == Limit.PARK and c[ACCEL_FIELD] > 0),
    ("hint_pot", lambda s, c: s.limit == Limit.POT),
)


def hint_for(state: Optional[CarState], controls: Tuple[int, ...]) -> str:
    if state is None:
        return ""
    return next((key for key, rule in HINTS if rule(state, controls)), "")


@dataclass(frozen=True)
class ReplayView:
    name: str
    position_s: float
    duration_s: float
    playing: bool
    speed: float


# Configuration only an admin changes; every other setting is a personal preference anyone may change.
ADMIN_SETTINGS = frozenset({"port", "interval_ms", "wheel", "camera", "camera_host", "camera_greeting", "log_folder"})
# A session event sounds twice: this app sound, and the car's buzzer melody for the same cue when
# the car is answering. When the car starts answering it hears the session already in place.
CUE_SOUNDS = {Cue.WELCOME: "welcome", Cue.DENIED: "denied", Cue.LOCKED: "locked", Cue.GOODBYE: "goodbye",
              Cue.GREET: "greet"}
GUEST_LCD_NAME = "GUEST"


@dataclass(frozen=True)
class UserView:
    id: str
    name: str
    role: str       # the Role value
    color: int


@dataclass(frozen=True)
class Frame:
    now: float
    live: bool                          # False while a run log is replayed
    state: Optional[CarState]           # what the car reports: None unless it answers (or is replayed)
    controls: Tuple[int, ...]           # live: the controls being sent; replay: the recorded ones
    reading: Optional[WheelReading]     # the wheel as read now (also during a replay)
    link: LinkSnapshot
    alerts: Tuple[Active, ...]
    hint: str
    trip: TripSummary                   # the trip so far (replay: the whole run)
    last_trip: Optional[TripSummary]    # the trip that ended when the ignition went off
    replay: Optional[ReplayView]
    pressed: int                        # wheel buttons that went down this tick (bit n-1 = button n)
    user: Optional[UserView]            # who is signed in; None for a guest or before sign-in
    guest: bool
    may_drive: bool                     # False: the car gets neutral controls
    camera: CameraSnapshot              # live stream, or the recorded video at the replay position
    cue: Optional[Tuple[Cue, str]]      # the last cue sent to the car and its name (what its LCD greets with)
    port_kind: str                      # carlink.ports kind of the port in use (or chosen)
    fault: str                          # carlink.faults key of what is wrong with the link, "" while replaying
    speed_fault: str                    # carlink.speed_watch reason the wheel speed is not believable, or ""


class Cockpit:
    def __init__(
        self,
        wheel: WheelInput,
        audio: Audio,
        audio_error: str = "",
        settings_path: Optional[Path] = None,
        log_dir: Optional[Path] = None,
        open_port: Callable[[str], object] = open_serial,
        clock: Callable[[], float] = time.monotonic,
        wall: Callable[[], float] = time.time,
        users_path: Optional[Path] = None,
        camera_factory: Callable[[], CameraLike] = CameraService,
        photo_dir: Optional[Path] = None,
    ) -> None:
        self._settings_path = settings_store.default_path() if settings_path is None else settings_path
        self.settings, self.settings_problems = settings_store.load(self._settings_path)
        self.settings_error = ""
        if users_path is None:
            users_path = (users_store.default_path() if settings_path is None
                          else settings_path.parent / "users.json")
        self._users, self.users_problems = users_store.load(users_path, wall)
        self.users_error = ""
        self._session_id: Optional[str] = None
        self._guest = False
        self.audio_error = audio_error
        self.default_log_dir = default_log_dir() if log_dir is None else log_dir
        self._clock = clock
        self._wall = wall
        self._wheel = wheel
        wheel.choose(self.settings.wheel)
        self._planner = SoundPlanner(audio, *self._volumes(), touch=self.settings.touch_sounds,
                                     drive_sound=self.settings.drive_sound)
        self._appliers = {
            "volume": lambda value: self._planner.set_volumes(*self._volumes()),
            "drive_volume": lambda value: self._planner.set_volumes(*self._volumes()),
            "touch_sounds": self._planner.set_touch,
            "drive_sound": self._planner.set_drive_sound,
            "wheel": self._wheel.choose,
        }
        self._link = Link(open_port=open_port, clock=clock, on_status=self._log_status)
        self.circuit = CircuitCheck(self._link)
        self._testing = False
        self._logger: Optional[CsvLogger] = None
        self._alerts = AlertTracker()
        self._trip = TripStats()
        self._trip_t: Optional[float] = None
        self._last_trip: Optional[TripSummary] = None
        self._ignition = False
        self._player: Optional[Player] = None
        self._run_trip: Optional[TripSummary] = None
        self._buttons_before = 0
        self._camera = camera_factory()
        self.photo_dir = default_photo_dir() if photo_dir is None else photo_dir
        self._frames: Optional[FrameReader] = None
        self._shown = CameraSnapshot()
        self._answering = False
        self._sent_cue: Optional[Tuple[Cue, str]] = None
        self._port_kinds: Dict[str, str] = {}
        self._speed_watch = SpeedWatch()
        self._last_tick = clock()

    # ---------- settings ----------

    def _volumes(self) -> Tuple[float, float]:
        return self.settings.volume / 100, self.settings.drive_volume / 100

    @property
    def log_dir(self) -> Path:
        """Where runs are recorded and listed for replay: the log_folder setting, else default_log_dir."""
        return Path(self.settings.log_folder) if self.settings.log_folder else self.default_log_dir

    def choose_log_folder(self, folder: str) -> None:
        """Records the next runs in folder ("" = default_log_dir); runs already recorded stay where they are.
        Raises PermissionError unless the user is an admin and OSError for a folder that cannot be written."""
        self._require_admin_or_first_run()
        if folder:
            path = Path(folder).expanduser()
            path.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryFile(dir=path):
                pass
            folder = str(path)
        self.set_setting("log_folder", folder)

    def set_setting(self, name: str, value) -> None:
        """Applies and saves one setting; raises ValueError for a value the setting refuses and
        PermissionError for an ADMIN_SETTINGS name unless the user is an admin (or there are no
        users yet, the first-run wizard). A failed save is kept in settings_error (the change
        still applies for this session)."""
        if name in ADMIN_SETTINGS:
            self._require_admin_or_first_run()
        self.settings = settings_store.changed(self.settings, name, value)
        self.settings_error = settings_store.save(self.settings, self._settings_path)
        self._appliers.get(name, lambda value: None)(value)

    # ---------- users ----------

    @property
    def users(self) -> Tuple[User, ...]:
        return self._users.users

    @property
    def first_run(self) -> bool:
        return not self._users.users

    @property
    def user(self) -> Optional[User]:
        """The signed-in user; None for a guest or before sign-in."""
        return None if self._session_id is None else self._users.find(self._session_id)

    @property
    def guest(self) -> bool:
        return self._guest

    @property
    def may_drive(self) -> bool:
        return self.user is not None

    def sign_in_pin(self, user_id: str, pin: str) -> PinResult:
        """Raises ValueError for an unknown user. A wrong PIN leaves the session as it was."""
        result = self._users.verify_pin(user_id, pin, self._clock())
        if result.ok:
            self._start_session(user_id)
            return result
        self._announce(Cue.LOCKED if result.locked_for_s else Cue.DENIED, self._lcd_name(user_id))
        return result

    def sign_in_face(self, user_id: str) -> None:
        """For the face recogniser, after it matched the face of user_id. Raises ValueError for an
        unknown user."""
        if self._users.find(user_id) is None:
            raise ValueError("unknown user")
        self._start_session(user_id)

    def face_rejected(self) -> None:
        """For the face recogniser, after a sign-in attempt failed: no enrolled face matched, or
        the head-turn check failed. The session stays as it was."""
        self._announce(Cue.DENIED, "")

    def greet(self, user_id: str) -> User:
        """For the car camera's greeter: an enrolled person stands in front of the car. They are
        greeted, not signed in. Raises ValueError for an unknown user."""
        user = self._users.find(user_id)
        if user is None:
            raise ValueError("unknown user")
        self._announce(Cue.GREET, lcd_name(user.name))
        return user

    @property
    def change_user_blocker(self) -> str:
        """Why the session cannot be left now ("gear": the car is driving), or "". Leaving it would
        stop a car that is in gear; the car must be in P, off, silent or not connected."""
        state = self._link.snapshot().live_state
        driving = self._player is None and state is not None and Status.IGNITION in state.status and state.gear != Gear.P
        return "gear" if driving else ""

    def _require_may_change_user(self) -> None:
        if self.change_user_blocker:
            raise PermissionError("shift to P first")

    def sign_in_guest(self) -> None:
        """Raises PermissionError while another session is open and the car is driving."""
        if self._session_id is not None or self._guest:
            self._require_may_change_user()
        self._session_id, self._guest = None, True
        self._announce(Cue.DENIED, GUEST_LCD_NAME)

    def sign_out(self) -> None:
        """The link stays up; the car gets neutral controls from the next tick. Raises
        PermissionError while the car is driving."""
        if self._session_id is None and not self._guest:
            return
        self._require_may_change_user()
        name = self._session_name()
        self._session_id, self._guest = None, False
        self._announce(Cue.GOODBYE, name)

    def _start_session(self, user_id: str) -> None:
        # The link sends the accel only after the pedal has read released once since its
        # controls went stale, so a pedal held down while signing in does not move the car.
        self._link.drop_controls()
        self._session_id, self._guest = user_id, False
        self._announce(Cue.WELCOME, self._lcd_name(user_id))

    def _lcd_name(self, user_id: str) -> str:
        user = self._users.find(user_id)
        return lcd_name(user.name) if user else ""

    def _session_name(self) -> str:
        return GUEST_LCD_NAME if self._guest else self._lcd_name(self._session_id or "")

    def _session_cue(self) -> Optional[Cue]:
        if self._session_id is not None:
            return Cue.WELCOME
        return Cue.DENIED if self._guest else None

    def _announce(self, cue: Cue, name: str) -> None:
        self._planner.session(CUE_SOUNDS[cue])
        if self._answering:
            self._link.send_cue(cue, name)
            self._sent_cue = (cue, name)

    def _require_admin(self) -> None:
        user = self.user
        if user is None or user.role is not Role.ADMIN:
            raise PermissionError("admin only")

    def _require_admin_or_first_run(self) -> None:
        if not self.first_run:
            self._require_admin()

    def _require_admin_or_self(self, user_id: str) -> None:
        if self._session_id != user_id:
            self._require_admin()

    def _save_users(self) -> None:
        self.users_error = self._users.save()

    def add_user(self, name: str, role: Role, color: int, pin: str) -> User:
        """Allowed for an admin, and for anyone while there are no users yet: that first user is
        always an admin and is signed in. Raises ValueError for bad input, PermissionError."""
        first = self.first_run
        if not first:
            self._require_admin()
        user = self._users.add(name, Role.ADMIN if first else role, color, pin)
        if first:
            self._start_session(user.id)
        self._save_users()
        return user

    def remove_user(self, user_id: str) -> None:
        self._require_admin()
        if user_id == self._session_id:
            raise PermissionError("cannot remove the signed-in user")
        self._users.remove(user_id)
        self._save_users()

    def remove_all_users(self) -> None:
        """Deletes every account with its PIN and faces and ends the session, which takes the program back
        to its first run. Admin only, and like sign-out refused while the car is driving (PermissionError)."""
        self._require_admin()
        self._require_may_change_user()
        name = self._session_name()
        self._users.remove_all()
        self._session_id, self._guest = None, False
        self._save_users()
        self._announce(Cue.GOODBYE, name)

    def set_role(self, user_id: str, role: Role) -> User:
        self._require_admin()
        user = self._users.set_role(user_id, role)
        self._save_users()
        return user

    def set_pin(self, user_id: str, pin: str) -> User:
        self._require_admin_or_self(user_id)
        user = self._users.set_pin(user_id, pin)
        self._save_users()
        return user

    def set_faces(self, user_id: str, templates: Iterable[bytes]) -> User:
        self._require_admin_or_self(user_id)
        user = self._users.set_faces(user_id, templates)
        self._save_users()
        return user

    def rename(self, user_id: str, name: str) -> User:
        self._require_admin_or_self(user_id)
        user = self._users.rename(user_id, name)
        self._save_users()
        return user

    # ---------- wheel ----------

    @property
    def wheel(self) -> WheelInput:
        return self._wheel

    # ---------- link ----------

    @property
    def log_error(self) -> str:
        return self._logger.error if self._logger else ""

    @property
    def settings_path(self) -> Path:
        return self._settings_path

    @property
    def log_path(self) -> Optional[Path]:
        return self._logger.path if self._logger else None

    def connect(self) -> None:
        """Connects to the port in the settings. Raises what Link.connect raises (and ValueError
        without a port); a failed connect leaves no log file. Ends a replay first."""
        if not self.settings.port:
            raise ValueError("no port chosen")
        self.close_run()
        self._close_log()
        self._logger = CsvLogger(self.log_dir)
        self._link.connect(self.settings.port, self.settings.interval_ms / 1000)

    def know_ports(self, kinds: Mapping[str, str]) -> None:
        """Port kinds (device -> carlink.ports kind) from the latest port listing. A port that has
        vanished keeps its kind, so "the cable was pulled" still names the stage it belonged to."""
        self._port_kinds.update(kinds)

    def _port_kind(self, device: str) -> str:
        return self._port_kinds.get(device) or port_kind(None, device)

    def disconnect(self) -> None:
        self.circuit.abort()
        self._link.disconnect()
        self._close_log()

    # ---------- replay ----------

    def open_run(self, path: Path) -> Run:
        """Replays a run log. Refused while connected, so a replay never hides the live car.
        Raises RuntimeError when connected, RunError or OSError for a bad file."""
        if self._link.snapshot().running:
            raise RuntimeError("disconnect before replaying a run")
        run = read_run(path)
        self._player = Player(run)
        self._run_trip = summarize(run.samples)
        self._close_frames()
        self._frames = FrameReader.open(path.with_suffix(""), run.started)
        self._alerts.reset()
        return run

    def close_run(self) -> None:
        if self._player is not None:
            self._player = None
            self._run_trip = None
            self._close_frames()
            self._alerts.reset()

    def play(self, playing: bool) -> None:
        if self._player is not None:
            at_end = self._player.position >= self._player.run.duration_s
            if playing and at_end:
                self._player.seek(0.0)
            self._player.playing = playing

    def seek(self, position_s: float) -> None:
        if self._player is not None:
            self._player.seek(position_s)

    def set_speed(self, speed: float) -> None:
        if self._player is not None:
            self._player.speed = speed

    def startup_sound(self) -> None:
        """The program's start-up sound, at the master volume; plays once however often it is called."""
        self._planner.startup()

    def touch_sound(self, name: str) -> None:
        self._planner.touch(name)

    def speak(self, prompt: str) -> None:
        """Spoken guidance in the UI language; a prompt without a voice stays silent."""
        self._planner.speak(self.settings.language, prompt)

    @property
    def muted(self) -> bool:
        return self._planner.muted

    def toggle_mute(self) -> None:
        self._planner.set_muted(not self._planner.muted)

    # ---------- camera ----------

    def _follow_camera(self, live: bool) -> CameraSnapshot:
        """Applies the camera settings and returns the picture to show: the live stream, or the recorded
        video at the replay position. The stream is closed during a replay; the camera serves one client."""
        on = self.settings.camera and live
        self._camera.set_target(self.settings.camera_host if on else None)
        log = self.log_path
        self._camera.set_recording(log.with_suffix("") if on and log is not None else None)
        if live:
            return self._camera.snapshot()
        return CameraSnapshot(state=NO_VIDEO) if self._frames is None else self._frames.at(self._player.position)

    def _close_frames(self) -> None:
        if self._frames is not None:
            self._frames.close()
            self._frames = None

    def set_camera_control(self, name: str, value: int) -> None:
        self._camera.set_control(name, value)

    def join_camera_wifi(self) -> None:
        """Raises PermissionError unless the user is an admin: it moves the laptop to another network."""
        self._require_admin_or_first_run()
        self._camera.join_wifi()

    def camera_bgr(self):
        """The live camera's newest frame as (BGR array, frame counter), or None; see CameraService.latest_bgr."""
        return self._camera.latest_bgr()

    def take_photo(self) -> Path:
        """Saves the picture last shown (live or replayed) into photo_dir. Raises ValueError when there is
        none, OSError when it cannot be written."""
        shown = self._shown
        if shown.state not in SHOWN or shown.jpeg is None:
            raise ValueError("no camera picture to save")
        return save_photo(shown.jpeg, self.photo_dir)

    # ---------- alerts ----------

    def dismiss(self, key: str) -> None:
        self._alerts.dismiss(key)

    @property
    def history(self) -> List[Event]:
        return list(self._alerts.history)

    # ---------- circuit check ----------

    def circuit_environment(self) -> Environment:
        return Environment(live=self._player is None, state=self._link.snapshot().live_state,
                           signed_in=self.user is not None)

    # ---------- the tick ----------

    def tick(self) -> Frame:
        now = self._clock()
        elapsed, self._last_tick = now - self._last_tick, now
        reading = self._wheel.poll()
        testing = self.circuit.active
        if self._testing and not testing:
            # Neutral controls kept the link fresh; the first reading after the check counts as one after a gap.
            self._link.drop_controls()
        self._testing = testing
        if reading is None:
            self._link.drop_controls()
        else:
            self._link.send(reading.controls() if self.may_drive and not testing else NEUTRAL_CONTROLS)
        self.circuit.tick(now, self.circuit_environment(), self._link.take_bench())
        snapshot = self._link.snapshot()
        buttons = reading.buttons if reading is not None else 0
        pressed, self._buttons_before = buttons & ~self._buttons_before, buttons

        live = self._player is None
        answering = live and snapshot.live_state is not None
        appeared = answering and not self._answering
        self._answering = answering
        cue = self._session_cue() if appeared else None
        if cue is not None:
            self._announce(cue, self._session_name())
        if live:
            state, controls, replay = snapshot.live_state, snapshot.controls, None
            self._follow_trip(state, now)
            trip = self._trip.summary()
        else:
            player = self._player
            player.advance(elapsed)
            sample = player.sample()
            state, controls = sample.state, sample.controls
            replay = ReplayView(player.run.path.name, player.position, player.run.duration_s,
                                player.playing, player.speed)
            trip = self._run_trip

        camera = self._shown = self._follow_camera(live)
        kind = self._port_kind(snapshot.device or self.settings.port)
        reason = link_fault(snapshot) if live else ""
        fault = fault_key(reason, kind) if reason else ""
        speed_fault = self._speed_watch.update(state if live else None, now)
        restarted_at = snapshot.car_restarted_at
        update = self._alerts.update(
            AlertInput(live=live, running=snapshot.running, wheel_lost=snapshot.wheel_lost, state=state,
                       fault=fault, port_kind=kind, speed_fault=speed_fault,
                       restart_age_s=None if restarted_at is None else snapshot.now - restarted_at,
                       audio_error=self.audio_error, log_error=self.log_error,
                       camera_on=self.settings.camera, camera_lost_s=camera.lost_for_s),
            now, self._wall())
        horn = bool(controls[BUTTONS_FIELD] & button_mask(HORN_BUTTON))
        self._planner.update(state, update.announce, horn, now)
        user = self.user
        hint = "hint_sign_in" if live and snapshot.running and user is None else hint_for(state, controls)
        return Frame(now=now, live=live, state=state, controls=controls, reading=reading, link=snapshot,
                     alerts=update.active, hint=hint, trip=trip,
                     last_trip=self._last_trip if live else None, replay=replay, pressed=pressed,
                     user=None if user is None else UserView(user.id, user.name, user.role.value, user.color),
                     guest=self._guest, may_drive=user is not None, camera=camera, cue=self._sent_cue,
                     port_kind=kind, fault=fault, speed_fault=speed_fault)

    def _follow_trip(self, state: Optional[CarState], now: float) -> None:
        """A trip runs from ignition on to ignition off; the ended one is kept until the next starts."""
        if state is None:
            return
        on = Status.IGNITION in state.status
        if on and not self._ignition:
            self._trip = TripStats()
            self._last_trip = None
        if on:
            self._trip.add(now, state)
        if self._ignition and not on:
            self._trip.add(now, state)
            self._last_trip = self._trip.summary()
        self._ignition = on

    def close(self) -> None:
        self.disconnect()
        self._camera.close()
        self._close_frames()
        self._planner.close()
        self._wheel.close()

    def _log_status(self, state: CarState, controls) -> None:
        logger = self._logger
        if logger is not None:
            logger.write(state, controls)

    def _close_log(self) -> None:
        if self._logger is not None:
            self._logger.close()
            self._logger = None
