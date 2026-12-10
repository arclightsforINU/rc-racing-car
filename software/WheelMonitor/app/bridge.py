"""Qt side of the program: runs the Cockpit on a timer and hands QML plain maps and lists.

QML reads `backend.<property>` (car, wheel, link, trip, lastTrip, replay, settings, strings, alerts,
history, ports, runs, series, runDetail, night, session, face, camera, circuit) and calls the slots below. Every property is a
JavaScript object or array rebuilt from carlink.views; a change signal goes out only when it changed.
"""
from __future__ import annotations

import logging
import time
from collections import deque
from pathlib import Path
from typing import Callable, Deque, Dict, List, Optional, Tuple

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication, QImage
from PySide6.QtQuick import QQuickImageProvider

from carlink import views
from carlink.circuit import STEP_BY_ID
from carlink.circuit_data import Catalog, describe_results
from carlink.health import Check, Console, Facts, run_checks
from carlink.ports import list_serial_ports
from applog import default_log_path, log_files
from carlink.report import default_report_dir, write_report
from carlink.camera_view import camera_map
from carlink.cockpit import (DISMISS_BUTTON, INFO_BUTTON, MUTE_BUTTON, NEXT_PAGE_BUTTON, PREVIOUS_PAGE_BUTTON, TICK_S,
                             VIEW_BUTTON, Cockpit, Frame, button_mask)
from carlink.replay import RunError, list_runs, read_run
from carlink.trip import summarize
from carcam.snapshot import LIVE
from carlink.car_state import Gear
from carlink.users import Role

_log = logging.getLogger(__name__)

SERIES_EVERY_TICKS = 5           # 10 Hz plots
SERIES_LENGTH = 300              # 30 s
RUN_SERIES_POINTS = 600          # samples drawn for a whole run
# backend.face while no face flow runs. prompt is a strings key; box is normalised 0-1 or None.
NO_FACE = {"available": False, "reason": "", "reasonKey": "", "mode": "", "stage": "", "prompt": "", "progress": 0.0,
           "poses": {"front": False, "left": False, "right": False},
           "box": None, "frame": 0, "userId": "", "done": False, "failed": False}
FACE_DONE = {"enrolled", "matched"}
FACE_FAILED = {"duplicate", "failed"}
CAMERA_ERROR_PROMPT = "face.camera_error"
# The engine's own wording (faceid.engine.available, app/main.open_face) for the reasons a person can
# act on, by prefix, and the strings key that says it in the interface language. Any other reason
# (a camera's or the OS's own text) has no key and is shown only in the diagnostics.
FACE_REASON_KEYS = (("opencv is not installed", "face.reason.no_opencv"),
                    ("face sign-in needs OpenCV", "face.reason.no_opencv"),
                    ("missing model files", "face.reason.no_models"))


# What a PermissionError from the cockpit says, as a strings key; its own text is the fallback.
DENIED_KEYS = {"admin only": "auth.adminOnly", "shift to P first": "auth.shiftToP"}


def face_reason_key(reason: str) -> str:
    return next((key for prefix, key in FACE_REASON_KEYS if reason.startswith(prefix)), "")


def _changed(name: str):
    """Declares a QVariant property backed by self._values[name] with its own change signal."""
    signal = Signal()

    def getter(self):
        return self._values[name]

    return signal, Property("QVariant", getter, notify=signal)


class Bridge(QObject):
    viewPressed = Signal()   # wheel button 7: switch Drive / Wheel
    infoPressed = Signal()   # wheel button 8: next Drive info view
    pageStepPressed = Signal(int)   # wheel buttons 9 and 10: -1 previous page, +1 next page
    dismissPressed = Signal()  # wheel button 11: close the alert on the banner
    mutePressed = Signal()     # wheel button 12: mute or unmute
    toast = Signal(str, str)  # level ("info", "error"), text

    carChanged, car = _changed("car")
    wheelChanged, wheel = _changed("wheel")
    linkChanged, link = _changed("link")
    tripChanged, trip = _changed("trip")
    lastTripChanged, lastTrip = _changed("lastTrip")
    replayChanged, replay = _changed("replay")
    settingsChanged, settings = _changed("settings")
    stringsChanged, strings = _changed("strings")
    alertsChanged, alerts = _changed("alerts")
    historyChanged, history = _changed("history")
    portsChanged, ports = _changed("ports")
    runsChanged, runs = _changed("runs")
    seriesChanged, series = _changed("series")
    runDetailChanged, runDetail = _changed("runDetail")
    nightChanged, night = _changed("night")
    sessionChanged, session = _changed("session")
    mutedChanged, muted = _changed("muted")
    demoChanged, demo = _changed("demo")
    faceChanged, face = _changed("face")
    healthChanged, health = _changed("health")
    circuitChanged, circuit = _changed("circuit")
    cameraChanged, camera = _changed("camera")

    def __init__(self, cockpit: Cockpit, strings: Dict[str, Dict[str, str]],
                 list_ports: Callable[[], List] = None, face=None, face_reason: str = "",
                 greeter=None, demo: Optional[Dict] = None, parent=None) -> None:
        """face: a faceid.FaceService, or None where face sign-in cannot run (face_reason says why).
        greeter: a faceid.Greeter for the car camera, or None (it needs the same face models)."""
        super().__init__(parent)
        self._cockpit = cockpit
        self._face = face
        self._greeter = greeter
        self._greeter_faces: Tuple = ()
        self._face_status = face.available() if face is not None else (False, face_reason)
        self._face_mode = ""
        self._webcam_error = ""   # the webcam's error from the last face flow, until a flow opens it fine
        self._face_user = ""
        self._face_handled = False
        self._face_spoken = ""    # the enrolment step last spoken, so each is said once per flow
        self._face_frame = 0
        self._face_preview = None
        self._face_preview_source = None
        self._camera_jpeg: Optional[bytes] = None
        self._camera_serial = 0
        self._catalog = Catalog()
        self._circuit_open = False
        self._all_strings = strings
        self._list_ports = list_ports or list_serial_ports
        # The wheel buttons that are not the car's. QML carries each out as the click it stands for, sound included.
        self._button_actions = {
            VIEW_BUTTON: self.viewPressed.emit,
            INFO_BUTTON: self.infoPressed.emit,
            PREVIOUS_PAGE_BUTTON: lambda: self.pageStepPressed.emit(-1),
            NEXT_PAGE_BUTTON: lambda: self.pageStepPressed.emit(1),
            DISMISS_BUTTON: self.dismissPressed.emit,
            MUTE_BUTTON: self.mutePressed.emit,
        }
        self._values: Dict[str, object] = {
            "car": {}, "wheel": {}, "link": {}, "trip": None, "lastTrip": None, "replay": {}, "settings": {},
            "strings": {}, "alerts": [], "history": [], "ports": [], "runs": [], "runDetail": None,
            "series": {}, "night": True, "session": {}, "muted": False,
            # The demo build's keyboard map (app/demo.py), shown with F1; "on" is false in the real program.
            "demo": demo or {"on": False, "keys": []},
            "face": dict(NO_FACE), "camera": {}, "health": [], "circuit": {}}
        self._series: Dict[str, Deque] = {key: deque(maxlen=SERIES_LENGTH)
                                          for key in ("output", "steering", "accel", "brake", "rear")}
        self._ticks = 0
        self._history_size = -1
        self._last_event = None
        self._publish_settings()
        self.refreshPorts()
        self.refreshRuns()
        self._timer = QTimer(self)
        self._timer.setInterval(round(TICK_S * 1000))
        self._timer.timeout.connect(self.tick)
        # Every map is filled before QML first reads it.
        self.tick()

    def start(self) -> None:
        self._timer.start()

    # ---------- publishing ----------

    def _set(self, name: str, value) -> None:
        if self._values[name] == value:
            return
        self._values[name] = value
        getattr(self, name + "Changed").emit()

    def _publish_settings(self) -> None:
        settings = self._cockpit.settings
        self._set("settings", {**vars(settings), "problems": list(self._cockpit.settings_problems),
                               "error": self._cockpit.settings_error, "logDir": str(self._cockpit.log_dir),
                               "logDirUrl": QUrl.fromLocalFile(str(self._cockpit.log_dir)).toString()})
        self._set("strings", self._all_strings[settings.language])

    def tick(self) -> None:
        try:
            frame = self._cockpit.tick()
        except Exception:
            # The link thread keeps sending neutral or stale-then-neutral controls on its own;
            # a failing tick must not take the window down with it.
            _log.exception("tick failed")
            return
        cockpit = self._cockpit
        self._set("car", views.car_map(frame))
        self._set("wheel", views.wheel_map(frame, cockpit.wheel))
        self._set("link", views.link_map(frame, cockpit.log_path, cockpit.log_error, time.time()))
        self._set("trip", views.trip_map(frame.trip))
        self._set("lastTrip", views.trip_map(frame.last_trip))
        self._set("replay", views.replay_map(frame))
        self._set("alerts", views.alerts_list(frame.alerts))
        self._publish_circuit()
        history = cockpit.history
        if len(history) != self._history_size or (history and history[-1] is not self._last_event):
            self._history_size = len(history)
            self._last_event = history[-1] if history else None
            self._set("history", views.history_list(history))
        self._set("night", self._is_night(frame))
        self._follow_face()
        self._publish_camera(frame)
        self._publish_session()
        self._ticks += 1
        if self._ticks % SERIES_EVERY_TICKS == 0:
            self._sample_series(frame)
            self._set("health", [vars(check) for check in self._checks(frame)])
            self._follow_greeter(frame)
        for button, act in self._button_actions.items():
            if frame.pressed & button_mask(button):
                act()
        self._set("muted", self._cockpit.muted)

    def _greets(self, frame: Frame) -> bool:
        """The welcome scene: the car camera streams and the car is parked or not answering."""
        state = frame.state
        return (self._greeter is not None and self._face_status[0] and self._cockpit.settings.camera_greeting
                and frame.live and frame.camera.state == LIVE and (state is None or state.gear == Gear.P))

    def _follow_greeter(self, frame: Frame) -> None:
        """Runs the greeter while _greets(), restarting it when the enrolled faces change."""
        faces = tuple((u.id, u.faces) for u in self._cockpit.users if u.faces) if self._greets(frame) else ()
        if faces != self._greeter_faces:
            self._greeter_faces = faces
            self._greeter.stop()
            if faces:
                self._greeter.start(self._cockpit.camera_bgr, self._enrolled())
        for user_id in self._greeter.take() if self._greeter is not None else ():
            try:
                user = self._cockpit.greet(user_id)
            except ValueError:
                continue   # removed while the greeter was looking
            text = self._all_strings[self._cockpit.settings.language]["greeting.toast"]
            self.toast.emit("info", text.replace("%1", user.name))

    def _checks(self, frame: Frame) -> List[Check]:
        cockpit = self._cockpit
        log = cockpit.log_path
        return run_checks(Facts(
            frame, cockpit.wheel, cockpit.settings, self._face_status, cockpit.audio_error, cockpit.log_error,
            log.name if log else "", Console(text for _, text in frame.link.console), self._webcam_error))

    # ---------- circuit check ----------

    def _circuit_text(self, language: str) -> str:
        return describe_results(self._values["circuit"].get("results", []), self._all_strings[language],
                                self._catalog, language)

    def _publish_circuit(self) -> None:
        circuit = self._cockpit.circuit
        self._set("circuit", {**circuit.view(self._cockpit.circuit_environment()), "open": self._circuit_open})
        if circuit.take_finished() is not None:
            _log.info("circuit check results:\n%s", self._circuit_text("en"))

    def _circuit_do(self, action: Callable[[], None]) -> None:
        """A wizard action; one that does not fit the moment (a double tap, a blocker) is logged, not shown."""
        try:
            action()
        except (PermissionError, ValueError, RuntimeError) as error:
            _log.warning("circuit check: %s", error)
        self._publish_circuit()

    @Slot()
    def circuitOpen(self) -> None:
        self._circuit_open = True
        self._publish_circuit()

    @Slot()
    def circuitReview(self) -> None:
        self._circuit_open = True
        self._circuit_do(self._cockpit.circuit.review)

    @Slot()
    def circuitStart(self) -> None:
        self._circuit_do(lambda: self._cockpit.circuit.start(self._cockpit.circuit_environment()))

    @Slot(str)
    def circuitRerun(self, step: str) -> None:
        self._circuit_do(lambda: self._cockpit.circuit.start(self._cockpit.circuit_environment(),
                                                             only=STEP_BY_ID[step].rerun_id))

    @Slot(str)
    def circuitAnswer(self, answer: str) -> None:
        self._circuit_do(lambda: self._cockpit.circuit.answer(answer))

    @Slot()
    def circuitConfirm(self) -> None:
        self._circuit_do(self._cockpit.circuit.confirm)

    @Slot()
    def circuitRepeat(self) -> None:
        self._circuit_do(self._cockpit.circuit.repeat)

    @Slot()
    def circuitJudge(self) -> None:
        self._circuit_do(self._cockpit.circuit.judge)

    @Slot()
    def circuitSkip(self) -> None:
        self._circuit_do(self._cockpit.circuit.skip)

    @Slot()
    def circuitRetry(self) -> None:
        self._circuit_do(self._cockpit.circuit.retry)

    @Slot()
    def circuitNext(self) -> None:
        self._circuit_do(self._cockpit.circuit.next)

    @Slot()
    def circuitLeave(self) -> None:
        """Ends the check wherever it is (the test frames stop) and closes its screens."""
        self._circuit_open = False
        self._cockpit.circuit.abort()
        self._circuit_do(self._cockpit.circuit.close)

    @Slot(str, result="QVariant")
    def circuitInfo(self, circuit_id: str):
        """The design page's card for one circuit in the interface language, or None."""
        return self._catalog.info(circuit_id, self._cockpit.settings.language, self._values["night"])

    @Slot()
    def exportReport(self) -> None:
        """Writes a zip for whoever debugs the car and opens its folder; see carlink.report."""
        cockpit = self._cockpit
        snapshot = {name: self._values[name] for name in ("health", "link", "car", "wheel", "settings", "alerts",
                                                          "history", "ports", "circuit")}
        snapshot["users"] = [{"name": u.name, "role": u.role.value, "hasFace": bool(u.faces)} for u in cockpit.users]
        try:
            path = write_report(default_report_dir(), snapshot, log_files(default_log_path()),
                                cockpit.settings_path, cockpit.log_dir, circuit_text=self._circuit_text("en"))
        except OSError as error:
            _log.exception("report failed")
            self.toast.emit("error", str(error))
            return
        _log.info("report written to %s", path)
        self.toast.emit("info", str(path))
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))

    def _is_night(self, frame: Frame) -> bool:
        theme = self._cockpit.settings.theme
        if theme != "headlights":
            return theme == "dark"
        return bool(frame.state is not None and self._values["car"].get("headlight"))

    def _sample_series(self, frame: Frame) -> None:
        state, wheel = frame.state, self._values["wheel"]
        self._series["output"].append(state.output if state else None)
        self._series["steering"].append(state.steering if state else None)
        self._series["accel"].append(wheel["accelPct"] if wheel["present"] else None)
        self._series["brake"].append(wheel["brakePct"] if wheel["present"] else None)
        self._series["rear"].append(state.rear_cm if state else None)
        self._set("series", {key: list(values) for key, values in self._series.items()})

    def _publish_session(self) -> None:
        cockpit = self._cockpit
        user = cockpit.user
        self._set("session", {
            "firstRun": cockpit.first_run,
            "user": None if user is None else _user_map(user),
            "guest": cockpit.guest,
            "mayDrive": cockpit.may_drive,
            "active": user is not None or cockpit.guest,
            "admin": user is not None and user.role is Role.ADMIN,
            "canChangeUser": not cockpit.change_user_blocker,
            "changeUserBlocker": cockpit.change_user_blocker,
            "users": [_user_map(u) for u in cockpit.users],
            "problems": list(cockpit.users_problems),
            "error": cockpit.users_error,
        })

    def _account(self, action: Callable[[], object]) -> Dict:
        """Runs one account change; QML gets {ok, error} back and the session is republished."""
        try:
            result = action()
        except (ValueError, PermissionError) as error:
            return {"ok": False, "error": str(error)}
        finally:
            self._publish_session()
        return {"ok": True, "error": "", "id": getattr(result, "id", "")}

    # ---------- slots: accounts ----------

    @Slot(str, str, result="QVariant")
    def signInPin(self, user_id: str, pin: str) -> Dict:
        try:
            result = self._cockpit.sign_in_pin(user_id, pin)
        except ValueError as error:
            return {"ok": False, "error": str(error), "lockedForS": 0, "attemptsLeft": 0}
        self._publish_session()
        return {"ok": result.ok, "error": "", "lockedForS": result.locked_for_s,
                "attemptsLeft": result.attempts_left}

    @Slot()
    def signInGuest(self) -> None:
        self._change_session(self._cockpit.sign_in_guest)

    @Slot()
    def signOut(self) -> None:
        self._change_session(self._cockpit.sign_out)

    def _toast_denied(self, error: PermissionError) -> None:
        key = DENIED_KEYS.get(str(error))
        self.toast.emit("error", self._all_strings[self._cockpit.settings.language][key] if key else str(error))

    def _change_session(self, change: Callable[[], None]) -> None:
        try:
            change()
        except PermissionError as error:
            self._toast_denied(error)
        self._publish_session()

    @Slot(str, str, int, str, result="QVariant")
    def addUser(self, name: str, role: str, color: int, pin: str) -> Dict:
        return self._account(lambda: self._cockpit.add_user(name, Role(role), color, pin))

    @Slot(str, result="QVariant")
    def removeUser(self, user_id: str) -> Dict:
        return self._account(lambda: self._cockpit.remove_user(user_id))

    @Slot(result="QVariant")
    def removeAllUsers(self) -> Dict:
        return self._account(self._cockpit.remove_all_users)

    @Slot(str, str, result="QVariant")
    def setRole(self, user_id: str, role: str) -> Dict:
        return self._account(lambda: self._cockpit.set_role(user_id, Role(role)))

    @Slot(str, str, result="QVariant")
    def setPin(self, user_id: str, pin: str) -> Dict:
        return self._account(lambda: self._cockpit.set_pin(user_id, pin))

    @Slot(str, str, result="QVariant")
    def renameUser(self, user_id: str, name: str) -> Dict:
        return self._account(lambda: self._cockpit.rename(user_id, name))

    # ---------- face sign-in ----------

    def _enrolled(self, except_id: str = "") -> Dict[str, List]:
        from faceid import template_from_bytes
        return {u.id: [template_from_bytes(t) for t in u.faces]
                for u in self._cockpit.users if u.faces and u.id != except_id}

    def _start_face(self, mode: str, user_id: str, start: Callable[[], None]) -> None:
        if self._face is not None:
            self._face_status = self._face.available()
        if not self._face_status[0]:
            return
        self._face_mode, self._face_user, self._face_handled = mode, user_id, False
        self._face_spoken = ""
        start()
        self._follow_face()

    @Slot(str)
    def startFaceEnroll(self, user_id: str) -> None:
        self._start_face("enroll", user_id, lambda: self._face.start_enrollment(self._enrolled(user_id)))

    @Slot()
    def startFaceSignIn(self) -> None:
        self._start_face("recognize", "", lambda: self._face.start_recognition(self._enrolled()))

    @Slot()
    def stopFace(self) -> None:
        if self._face is not None:
            self._face.stop()
        self._face_mode = ""
        self._follow_face()

    def face_preview(self) -> Optional[QImage]:
        """The latest mirrored camera frame for the "face" image provider."""
        return self._face_preview

    def _follow_face(self) -> None:
        available, reason = self._face_status
        if not self._face_mode:
            self._set("face", {**NO_FACE, "available": available, "reason": reason,
                               "reasonKey": face_reason_key(reason)})
            return
        snap = self._face.snapshot()
        self._webcam_error = snap.error
        view = snap.view
        if snap.preview is not None and snap.preview is not self._face_preview_source:
            rgb = snap.preview
            self._face_preview_source = rgb
            self._face_preview = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.strides[0],
                                        QImage.Format.Format_RGB888).copy()
            self._face_frame += 1
        stage = view.stage if view else ("failed" if snap.error else "starting" if snap.running else "")
        prompt = CAMERA_ERROR_PROMPT if snap.error and not view else (view.prompt if view else "")
        done_poses = set(getattr(view, "poses_done", ()))
        box = view.box if view else None
        self._set("face", {
            **NO_FACE, "available": available, "reason": snap.error or reason,
            "reasonKey": face_reason_key(snap.error or reason), "mode": self._face_mode,
            "stage": stage, "prompt": prompt, "progress": view.progress if view else 0.0,
            "poses": {name: name in done_poses for name in NO_FACE["poses"]},
            "box": None if box is None else {"x": box[0], "y": box[1], "w": box[2], "h": box[3]},
            "frame": self._face_frame, "userId": getattr(view, "user_id", "") or self._face_user,
            "done": stage in FACE_DONE, "failed": stage in FACE_FAILED or bool(snap.error)})
        self._speak_step(getattr(view, "step", ""))
        if view is None or self._face_handled:
            return
        if stage in FACE_DONE:
            self._face_handled = True
            self._finish_face(view)
        elif stage == "failed" and self._face_mode == "recognize":
            # A person the recogniser turned away (camera errors have no view and are not people).
            self._face_handled = True
            self._cockpit.face_rejected()

    def _speak_step(self, step: str) -> None:
        """Speaks each step of an enrolment once, as the flow reaches it. The flow, not a view, decides: a
        view opened later would otherwise read the finished flow's last step as new and say it again."""
        if not step or step == self._face_spoken:
            return
        self._face_spoken = step
        self._cockpit.speak(step)

    def _finish_face(self, view) -> None:
        try:
            if self._face_mode == "enroll":
                self._cockpit.set_faces(self._face_user, view.templates)
            else:
                self._cockpit.sign_in_face(view.user_id)
        except (ValueError, PermissionError) as error:
            self.toast.emit("error", str(error))
        self._face.stop()
        if self._face_mode == "recognize":
            self._face_mode = ""
        self._publish_session()

    # ---------- camera ----------

    def _publish_camera(self, frame: Frame) -> None:
        jpeg = frame.camera.jpeg
        if jpeg is not self._camera_jpeg:  # the service and the replay reader keep one object per frame
            self._camera_jpeg = jpeg
            self._camera_serial += 1
        self._set("camera", camera_map(frame, self._cockpit.settings, self._camera_serial))

    def camera_jpeg(self) -> Optional[bytes]:
        """The JPEG of the picture being shown (live or replayed), for the "camera" image provider."""
        return self._camera_jpeg

    @Slot(str, "QVariant")
    def setCameraControl(self, name: str, value) -> None:
        """One of the camera's /control variables (framesize, quality, brightness, hmirror, vflip, led_intensity)."""
        self._cockpit.set_camera_control(name, round(value))

    @Slot(result="QVariant")
    def takePhoto(self) -> Dict:
        try:
            path = self._cockpit.take_photo()
        except (ValueError, OSError) as error:
            return {"ok": False, "name": "", "path": "", "error": str(error)}
        return {"ok": True, "name": path.name, "path": str(path), "error": ""}

    @Slot()
    def joinCameraWifi(self) -> None:
        try:
            self._cockpit.join_camera_wifi()
        except PermissionError as error:
            self._toast_denied(error)

    # ---------- slots ----------

    @Slot()
    def connectCar(self) -> None:
        try:
            self._cockpit.connect()
        except Exception as error:  # serial.SerialException, ValueError, OSError: all reported alike
            self.toast.emit("error", str(error) or type(error).__name__)

    @Slot()
    def disconnectCar(self) -> None:
        self._cockpit.disconnect()

    @Slot()
    def refreshPorts(self) -> None:
        ports = self._list_ports()
        self._cockpit.know_ports({p["device"]: p["kind"] for p in ports})
        self._set("ports", ports)

    @Slot(str, "QVariant")
    def setSetting(self, name: str, value) -> None:
        current = getattr(self._cockpit.settings, name, None)
        if isinstance(current, int) and not isinstance(current, bool) and isinstance(value, float):
            value = round(value)  # QML numbers arrive as float
        try:
            self._cockpit.set_setting(name, value)
        except ValueError as error:
            self.toast.emit("error", str(error))
        except PermissionError as error:
            self._toast_denied(error)
        self._publish_settings()

    @Slot(str)
    def dismiss(self, key: str) -> None:
        self._cockpit.dismiss(key)

    @Slot()
    def refreshRuns(self) -> None:
        runs = []
        for path in list_runs(self._cockpit.log_dir):
            try:
                size = path.stat().st_size
            except OSError:
                continue
            runs.append({"path": str(path), "name": path.name, "sizeKb": round(size / 1024, 1)})
        self._set("runs", runs)

    @Slot(str)
    def selectRun(self, path: str) -> None:
        """Reads a run for the log list: its summary and a thinned series for the chart."""
        try:
            run = read_run(Path(path))
        except (RunError, OSError) as error:
            self._set("runDetail", {"path": path, "error": str(error)})
            return
        step = max(1, len(run.samples) // RUN_SERIES_POINTS)
        picked = run.samples[::step]
        self._set("runDetail", {
            "path": path, "error": "", "name": run.path.name, "started": run.started.isoformat(timespec="seconds"),
            "durationS": round(run.duration_s, 1), "frames": len(run.samples),
            "trip": views.trip_map(summarize(run.samples)),
            "t": [round(s.t, 2) for s in picked],
            "output": [s.state.output for s in picked],
            "steering": [s.state.steering for s in picked],
            "rear": [s.state.rear_cm for s in picked],
            "gear": [views.GEAR_TEXT[s.state.gear] for s in picked],
        })

    @Slot(str)
    def openRun(self, path: str) -> None:
        try:
            self._cockpit.open_run(Path(path))
        except (RuntimeError, RunError, OSError) as error:
            self.toast.emit("error", str(error))

    @Slot()
    def closeRun(self) -> None:
        self._cockpit.close_run()

    @Slot(bool)
    def play(self, playing: bool) -> None:
        self._cockpit.play(playing)

    @Slot(float)
    def seek(self, position_s: float) -> None:
        self._cockpit.seek(position_s)

    @Slot(float)
    def setSpeed(self, speed: float) -> None:
        self._cockpit.set_speed(speed)

    @Slot()
    def toggleMute(self) -> None:
        self._cockpit.toggle_mute()

    @Slot(str)
    def uiSound(self, name: str) -> None:
        try:
            self._cockpit.touch_sound(name)
        except ValueError:
            _log.exception("QML asked for a sound that does not exist")

    @Slot(str)
    def chooseLogFolder(self, url: str) -> None:
        """url: the folder dialog's file URL, or "" for the default folder."""
        try:
            self._cockpit.choose_log_folder(QUrl(url).toLocalFile() if url else "")
        except OSError as error:
            text = self._all_strings[self._cockpit.settings.language]["settings.logs.unwritable"]
            self.toast.emit("error", text.replace("%1", str(error)))
        self._publish_settings()

    @Slot()
    def openLogFolder(self) -> None:
        folder = self._cockpit.log_dir
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    @Slot(str)
    def copyText(self, text: str) -> None:
        QGuiApplication.clipboard().setText(text)

    def close(self) -> None:
        self._timer.stop()
        if self._face is not None:
            self._face.stop()
        if self._greeter is not None:
            self._greeter.stop()
        self._cockpit.close()


class FacePreviewProvider(QQuickImageProvider):
    """Serves "image://face/preview/<n>"; the number only changes the URL so QML reloads."""

    def __init__(self, bridge: Bridge) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._bridge = bridge

    def requestImage(self, image_id, size, requested_size):
        image = self._bridge.face_preview()
        return QImage() if image is None else image


class CameraImageProvider(QQuickImageProvider):
    """Serves "image://camera/live/<n>" and "image://camera/replay/<n>": the picture being shown, decoded
    when QML asks. The number only changes the URL so QML reloads."""

    def __init__(self, bridge: Bridge) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._bridge = bridge

    def requestImage(self, image_id, size, requested_size):
        jpeg = self._bridge.camera_jpeg()
        return QImage() if jpeg is None else QImage.fromData(jpeg, "JPEG")


def _user_map(user) -> Dict:
    return {"id": user.id, "name": user.name, "role": user.role.value, "color": user.color,
            "hasFace": bool(user.faces)}
