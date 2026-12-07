"""Toolkit-free dashboard model and the monitor texts shared by both platform UIs.

build_view() turns a link snapshot into plain values (strings, colours as hex) that the
Tk and Qt panels only draw. Languages are "ko" and "en".
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from .car_state import CarState, Gear, Status
from .link import LinkSnapshot
from .protocol import encode_control

DASH = "-"

STRINGS = {
    "ko": {
        "gear": "기어", "speed": "속도", "battery": "배터리", "front": "앞 거리",
        "rear": "뒤 거리", "run_time": "주행 시간",
        "ignition": "시동", "brake": "브레이크등", "headlight": "전조등", "high_beam": "상향",
        "left": "좌", "right": "우", "hazard": "비상", "reverse_light": "후진등",
        "signal_lost": "신호 끊김", "emergency": "긴급제동", "school_zone": "스쿨존",
        "battery_warning": "배터리 경고", "battery_stop": "배터리 정지",
        "time_warning": "시간 경고", "time_stop": "시간 정지", "sensor_fault": "센서 이상",
        "not_connected": "연결 안 됨", "port_error": "포트 오류, 다시 연결하는 중",
        "no_response": "차 응답 없음", "wheel_lost": "핸들 없음",
        "audio_off": "소리 꺼짐", "log_error": "기록 오류",
        "show_dashboard": "계기판 보기 (버튼 7)", "show_wheel": "핸들 입력 보기 (버튼 7)",
        "steering": "조향", "brake_axis": "브레이크", "accel": "엑셀", "buttons": "버튼",
        "total": "누적", "status": "상태", "output": "출력", "face": "얼굴", "seq": "순번",
        "waiting": "유효한 24바이트 상태 신호를 기다리는 중입니다.",
        "no_data": "아직 전송된 데이터가 없습니다.",
        "connected": "연결됨", "serial_error": "시리얼 오류", "retrying": "1초마다 다시 시도",
    },
    "en": {
        "gear": "Gear", "speed": "Speed", "battery": "Battery", "front": "Front",
        "rear": "Rear", "run_time": "Run time",
        "ignition": "Ignition", "brake": "Brake", "headlight": "Headlight", "high_beam": "High beam",
        "left": "Left", "right": "Right", "hazard": "Hazard", "reverse_light": "Reverse",
        "signal_lost": "Signal lost", "emergency": "Emergency brake", "school_zone": "School zone",
        "battery_warning": "Battery warn", "battery_stop": "Battery stop",
        "time_warning": "Time warn", "time_stop": "Time stop", "sensor_fault": "Sensor fault",
        "not_connected": "Not connected", "port_error": "Port error, reconnecting",
        "no_response": "No response from car", "wheel_lost": "Wheel lost",
        "audio_off": "Sound off", "log_error": "Log error",
        "show_dashboard": "Dashboard (button 7)", "show_wheel": "Wheel inputs (button 7)",
        "steering": "Steering", "brake_axis": "Brake", "accel": "Accelerator", "buttons": "Buttons",
        "total": "total", "status": "Status", "output": "Output", "face": "Face", "seq": "Seq",
        "waiting": "Waiting for a valid 24-byte status frame.",
        "no_data": "No data has been sent yet.",
        "connected": "Connected", "serial_error": "Serial error", "retrying": "retrying every 1 s",
    },
}

GEAR_TEXT = {Gear.R: "R", Gear.P: "P", Gear.FIRST: "1", Gear.SECOND: "2", Gear.THIRD: "3"}

LAMP_OFF_COLOR = "#292d34"
LAMP_OFF_TEXT_COLOR = "#68707d"
LAMP_ON_TEXT_COLOR = "#111318"
LEVEL_COLORS = {"ok": "#38b86a", "light": "#42a5f5", "stop": "#e04b4b",
                "warn": "#ffb020", "alert": "#e04b4b"}
BANNER_COLORS = {"not_connected": "#6b7280", "port_error": "#e04b4b", "no_response": "#e04b4b",
                 "wheel_lost": "#e04b4b"}

LAMP_ROWS: Tuple[Tuple[Tuple[Status, str, str], ...], ...] = (
    ((Status.IGNITION, "ignition", "ok"),
     (Status.BRAKE_LIGHT, "brake", "stop"),
     (Status.HEADLIGHT, "headlight", "light"),
     (Status.HIGH_BEAM, "high_beam", "light"),
     (Status.LEFT, "left", "ok"),
     (Status.RIGHT, "right", "ok"),
     (Status.HAZARD, "hazard", "warn"),
     (Status.REVERSE_LIGHT, "reverse_light", "light")),
    ((Status.SIGNAL_LOST, "signal_lost", "alert"),
     (Status.EMERGENCY_BRAKE, "emergency", "alert"),
     (Status.SCHOOL_ZONE, "school_zone", "warn"),
     (Status.BATTERY_WARNING, "battery_warning", "warn"),
     (Status.BATTERY_STOP, "battery_stop", "alert"),
     (Status.TIME_WARNING, "time_warning", "warn"),
     (Status.TIME_STOP, "time_stop", "alert"),
     (Status.SENSOR_FAULT, "sensor_fault", "warn")),
)


@dataclass(frozen=True)
class Field:
    key: str
    caption: str
    text: str


@dataclass(frozen=True)
class Lamp:
    label: str
    on: bool
    color: str
    text_color: str


@dataclass(frozen=True)
class DashboardView:
    hero: Field
    tiles: Tuple[Field, ...]
    lamp_rows: Tuple[Tuple[Lamp, ...], ...]
    banner: str
    banner_color: str
    notes: Tuple[str, ...]


def _distance_text(cm: Optional[int]) -> str:
    return DASH if cm is None else f"{cm} cm"


def _speed_text(cm_s: int) -> str:
    # The stage 1 car has no speed sensor and always sends 0.
    return DASH if cm_s == 0 else f"{cm_s} cm/s"


def _battery_text(mv: Optional[int]) -> str:
    return DASH if mv is None else f"{mv / 1000:.2f} V"


def _run_time_text(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


def _field_texts(state: Optional[CarState]) -> dict:
    if state is None:
        return {key: DASH for key in ("gear", "speed", "battery", "front", "rear", "run_time")}
    return {
        "gear": GEAR_TEXT[state.gear],
        "speed": _speed_text(state.speed_cm_s),
        "battery": _battery_text(state.battery_mv),
        "front": _distance_text(state.front_cm),
        "rear": _distance_text(state.rear_cm),
        "run_time": _run_time_text(state.run_time_s),
    }


def _hero_key(state: Optional[CarState]) -> str:
    in_reverse = state is not None and state.gear == Gear.R
    return "rear" if in_reverse else "speed"


def _lamp(state: Optional[CarState], strings: dict, bit: Status, key: str, level: str) -> Lamp:
    on = state is not None and bit in state.status
    return Lamp(
        label=strings[key],
        on=on,
        color=LEVEL_COLORS[level] if on else LAMP_OFF_COLOR,
        text_color=LAMP_ON_TEXT_COLOR if on else LAMP_OFF_TEXT_COLOR,
    )


def _banner_key(snapshot: LinkSnapshot) -> str:
    if not snapshot.running:
        return "not_connected"
    if not snapshot.connected:
        return "port_error"
    if snapshot.no_response:
        return "no_response"
    return "wheel_lost" if snapshot.wheel_lost else ""


def build_view(snapshot: LinkSnapshot, lang: str, audio_error: str = "", log_error: str = "") -> DashboardView:
    """Values show DASH, and the lamps stay off, unless the car is answering."""
    strings = STRINGS[lang]
    state = snapshot.live_state
    texts = _field_texts(state)
    hero_key = _hero_key(state)
    fields = [Field(key, strings[key], texts[key]) for key in
              ("gear", "speed", "battery", "front", "rear", "run_time")]
    banner = _banner_key(snapshot)
    notes = []
    if audio_error:
        notes.append(f"{strings['audio_off']}: {audio_error}")
    if log_error:
        notes.append(f"{strings['log_error']}: {log_error}")
    return DashboardView(
        hero=next(field for field in fields if field.key == hero_key),
        tiles=tuple(field for field in fields if field.key != hero_key),
        lamp_rows=tuple(tuple(_lamp(state, strings, *row) for row in group) for group in LAMP_ROWS),
        banner=strings[banner] if banner else "",
        banner_color=BANNER_COLORS.get(banner, ""),
        notes=tuple(notes),
    )


def view_switch_caption(showing_dashboard: bool, lang: str) -> str:
    """Caption of the button that switches to the other view."""
    return STRINGS[lang]["show_wheel" if showing_dashboard else "show_dashboard"]


def tx_text(snapshot: LinkSnapshot, lang: str) -> str:
    """Shows the controls the link actually sends (neutral while the wheel is lost)."""
    strings = STRINGS[lang]
    if snapshot.tx_bytes == 0:
        return strings["no_data"]
    steering, brake, accel, buttons, pov = snapshot.controls
    payload = encode_control(snapshot.controls)[2:12]
    return (f"{strings['steering']}={steering}  {strings['brake_axis']}={brake}  {strings['accel']}={accel}\n"
            f"{strings['buttons']}=0b{buttons:013b} ({buttons})  POV={pov}\n"
            f"14B: AA 55 | {payload.hex(' ').upper()} | 55 AA  /  {strings['total']} {snapshot.tx_bytes} bytes")


def rx_text(snapshot: LinkSnapshot, lang: str) -> str:
    strings = STRINGS[lang]
    state = snapshot.state
    if state is None:
        return strings["waiting"]
    return (f"{strings['seq']}={state.seq}  {strings['gear']}={GEAR_TEXT[state.gear]}  "
            f"{strings['output']}={state.output}  {strings['steering']}={state.steering}  "
            f"{strings['face']}={state.face}\n"
            f"{strings['status']}=0b{int(state.status):016b}\n"
            f"24B: {state.raw.hex(' ').upper()}  /  {strings['total']} {snapshot.rx_bytes} bytes")


def link_status_text(snapshot: LinkSnapshot, lang: str) -> Tuple[str, bool]:
    """Serial status line and whether it is healthy. Meaningful while snapshot.running."""
    strings = STRINGS[lang]
    wheel = f" / {strings['wheel_lost']}" if snapshot.wheel_lost else ""
    if snapshot.connected:
        interval_ms = round(snapshot.interval_s * 1000)
        return (f"{strings['connected']}: {snapshot.device} @ {snapshot.baud} baud / {interval_ms}ms{wheel}",
                not snapshot.wheel_lost)
    return (f"{strings['serial_error']}: {snapshot.error} ({strings['retrying']}){wheel}", False)
