"""Plain dicts and lists for the UI, built from a Frame. No toolkit; the Qt bridge only hands them on.

Keys are lowerCamelCase because QML reads them as JavaScript object properties. Missing values are
None (shown as a dash), never a number that could be read as a measurement.
"""
from __future__ import annotations

import time
from typing import Dict, List, Optional, Sequence

from wheel import CENTRED, FULL, WheelInput, WheelReading

from .alerts import Active, Event
from .car_rules import RUN_STOP_S, RUN_WARN_S, gear_cap_pct, max_output_pct, output_cap_pct
from .car_state import FACE_GREETING, CarState, Gear, Status
from .cockpit import Frame
from .faults import FAULT_KEYS, PORT_REASONS
from .lcd_text import lcd_lines
from .protocol import SERIAL_BAUD, encode_control
from .trip import TripSummary

# The drive gauge spans the output the car can reach at the max output set, reverse to forward, so turning the
# potentiometer down rescales it; it never spans less than this much forward, so its ticks stay apart.
GAUGE_MIN_TOP_PCT = 10


def gauge_range_pct(state: Optional[CarState]) -> List[int]:
    top = max(GAUGE_MIN_TOP_PCT, max_output_pct(state))
    return [-gear_cap_pct(Gear.R, top), gear_cap_pct(Gear.THIRD, top)]


GEAR_TEXT = {Gear.R: "R", Gear.P: "P", Gear.FIRST: "1", Gear.SECOND: "2", Gear.THIRD: "3"}
GEAR_ORDER = ("R", "P", "1", "2", "3")
EXPECTED_STATUS_HZ = 20.0  # the car sends a status frame every 50 ms

_LAMPS = {
    "headlight": Status.HEADLIGHT, "highBeam": Status.HIGH_BEAM, "left": Status.LEFT, "right": Status.RIGHT,
    "hazard": Status.HAZARD, "brake": Status.BRAKE_LIGHT, "reverse": Status.REVERSE_LIGHT,
    "signalLost": Status.SIGNAL_LOST, "emergencyBrake": Status.EMERGENCY_BRAKE, "schoolZone": Status.SCHOOL_ZONE,
    "batteryWarning": Status.BATTERY_WARNING, "batteryStop": Status.BATTERY_STOP,
    "timeWarning": Status.TIME_WARNING, "timeStop": Status.TIME_STOP, "sensorFault": Status.SENSOR_FAULT,
}


def car_map(frame: Frame) -> Dict:
    state = frame.state
    base = {"present": state is not None, "live": frame.live, "hint": frame.hint,
            "warnAtS": RUN_WARN_S, "stopAtS": RUN_STOP_S}
    if state is None:
        return {**base, "gear": "", "ignition": False, "output": 0, "steering": 0, "capPct": None, "maxOutputPct": None, "gaugeRangePct": gauge_range_pct(None),
                "limit": "", "headlightMode": "", "wiper": 0, "face": 0, "speedCmS": None, "frontCm": None,
                "rearCm": None, "batteryMv": None, "runTimeS": 0, "remainingS": RUN_STOP_S, "seq": None,
                "statusBits": 0, "lcdText": [], "hasFrontSonar": False, "hasWheelSpeed": False,
                **{name: False for name in _LAMPS}}
    return {
        **base,
        "gear": GEAR_TEXT[state.gear],
        "ignition": Status.IGNITION in state.status,
        "output": state.output,
        "steering": state.steering,
        "capPct": output_cap_pct(state),
        "maxOutputPct": state.max_output_pct,
        "gaugeRangePct": gauge_range_pct(state),
        "limit": state.limit.name.lower(),
        "headlightMode": state.headlight_mode.name.lower(),
        "wiper": state.wiper,
        "face": state.face,
        # Without the sensor the car sends 0 for "not measured"; with it, 0 is a measurement.
        "speedCmS": state.speed_cm_s if state.has_wheel_speed else None,
        "frontCm": state.front_cm,
        "rearCm": state.rear_cm,
        "batteryMv": state.battery_mv,
        "runTimeS": state.run_time_s,
        "remainingS": max(RUN_STOP_S - state.run_time_s, 0),
        "seq": state.seq,
        "statusBits": int(state.status),
        "lcdText": list(lcd_lines(*frame.cue)) if state.face == FACE_GREETING and frame.cue else [],
        "hasFrontSonar": state.has_front_sonar,
        "hasWheelSpeed": state.has_wheel_speed,
        **{name: bit in state.status for name, bit in _LAMPS.items()},
    }


def _percent(value: int) -> float:
    return round(value * 100 / FULL, 1)


def wheel_map(frame: Frame, wheel: WheelInput) -> Dict:
    reading: Optional[WheelReading] = frame.reading
    device = wheel.device
    values = {"present": reading is not None, "name": device.name if device else "",
              "backend": wheel.backend.label, "problem": wheel.problem(),
              "devices": [d.name for d in wheel.devices], "choice": wheel.choice}
    if reading is None:
        return {**values, "steering": None, "steeringPct": 0.0, "brakePct": 0.0, "accelPct": 0.0,
                "brakeRaw": None, "accelRaw": None, "buttons": 0, "dpad": CENTRED}
    return {**values,
            "steering": reading.steering,
            "steeringPct": round((reading.steering - 0x8000) * 100 / 0x7FFF, 1),
            "brakePct": _percent(reading.brake), "accelPct": _percent(reading.accel),
            # What the wheel itself reports: the pedals read FULL when released.
            "brakeRaw": FULL - reading.brake, "accelRaw": FULL - reading.accel,
            "buttons": reading.buttons, "dpad": reading.dpad}


def link_quality(frame: Frame) -> int:
    """0-100 from the status frame rate; 0 while the car is silent."""
    link = frame.link
    if not link.running or link.no_response:
        return 0
    return int(min(link.rx_hz / EXPECTED_STATUS_HZ, 1.0) * 100)


def _hex(data: bytes) -> str:
    return data.hex(" ").upper()


def console_list(frame: Frame, wall_now: float) -> List[Dict]:
    """The car's console lines, oldest first, stamped with the local time they arrived."""
    offset = wall_now - frame.link.now
    return [{"at": time.strftime("%H:%M:%S", time.localtime(offset + at)), "text": text}
            for at, text in frame.link.console]


def link_map(frame: Frame, log_path, log_error: str, wall_now: float) -> Dict:
    link = frame.link
    state = frame.state if frame.live else None
    return {
        "running": link.running, "connected": link.connected, "noResponse": link.no_response,
        "wheelLost": link.wheel_lost, "error": link.error, "port": link.device, "baud": SERIAL_BAUD,
        "intervalMs": round(link.interval_s * 1000), "txHz": link.tx_hz, "rxHz": link.rx_hz,
        "txFrames": link.tx_frames, "rxFrames": link.rx_frames, "seqGaps": link.seq_gaps,
        "rejected": link.rejected_frames, "txBytes": link.tx_bytes, "rxBytes": link.rx_bytes,
        "quality": link_quality(frame),
        "controls": list(link.controls),
        "txHex": _hex(encode_control(link.controls)) if link.tx_frames else "",
        "rxHex": _hex(link.state.raw) if link.state is not None and link.state.raw else "",
        "rxAgeMs": None if link.received_at is None else round((link.now - link.received_at) * 1000),
        "carAnswering": state is not None,
        # The faults.fault_key of what is wrong, split by where it is: the port, or the car beyond it.
        "portFault": frame.fault if FAULT_KEYS.get(frame.fault) in PORT_REASONS else "",
        "carFault": "" if FAULT_KEYS.get(frame.fault) in PORT_REASONS else frame.fault,
        "portKind": frame.port_kind, "carRestarts": link.car_restarts, "sketchVersion": link.sketch_version,
        "logPath": str(log_path) if log_path else "", "logError": log_error,
        "console": console_list(frame, wall_now),
    }


def _rounded(value: Optional[float]) -> Optional[float]:
    return None if value is None else round(value, 1)


def trip_map(trip: Optional[TripSummary]) -> Optional[Dict]:
    if trip is None:
        return None
    return {"durationS": round(trip.duration_s, 1), "movingS": round(trip.moving_s, 1),
            "maxForwardPct": trip.max_forward_pct, "maxReversePct": trip.max_reverse_pct,
            "shifts": trip.shifts, "warnings": trip.warnings, "minRearCm": trip.min_rear_cm,
            "distanceCm": _rounded(trip.distance_cm), "maxSpeedCmS": trip.max_speed_cm_s,
            "avgSpeedCmS": _rounded(trip.avg_speed_cm_s),
            "gearS": {GEAR_TEXT[gear]: round(seconds, 1) for gear, seconds in trip.gear_s.items()}}


def alerts_list(alerts: Sequence[Active]) -> List[Dict]:
    return [{"key": a.key, "level": int(a.level), "since": a.since, "dismissed": a.dismissed} for a in alerts]


def history_list(events: Sequence[Event]) -> List[Dict]:
    """Newest first."""
    return [{"key": e.key, "level": int(e.level), "at": e.at, "raised": e.raised} for e in reversed(events)]


def replay_map(frame: Frame) -> Dict:
    replay = frame.replay
    if replay is None:
        return {"active": False, "name": "", "positionS": 0.0, "durationS": 0.0, "playing": False, "speed": 1.0}
    return {"active": True, "name": replay.name, "positionS": round(replay.position_s, 2),
            "durationS": round(replay.duration_s, 2), "playing": replay.playing, "speed": replay.speed}
