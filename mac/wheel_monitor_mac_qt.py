import math
import os
import sys
import time
import traceback
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")
os.environ.setdefault("SDL_JOYSTICK_HIDAPI", "0")

import pygame
import serial
from serial.tools import list_ports

from macos_hid import K_IOHID_ACCESS_GRANTED, MacHIDControllerBackend, MacHIDError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from carlink import dashboard
from carlink.session import Session

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


JOY_POVCENTERED = 0xFFFF
LANGUAGE = "en"

STEERING_AXIS = 0
BRAKE_AXIS = 1
ACCELERATOR_AXIS = 2
HAT_INDEX = 0
MAX_BUTTONS = 13
CONTROLLER_REFRESH_SECONDS = 1.5
LOG_PATH = Path.home() / "Library" / "Logs" / "WheelMonitorMac.log"


def write_log(message):
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as log:
            log.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}\n")
    except OSError:
        pass


def log_exception(context):
    write_log(context + "\n" + traceback.format_exc())


@dataclass
class ControllerState:
    steering: int = 32768
    brake_raw: int = 65535
    accelerator_raw: int = 65535
    buttons: int = 0
    pov: int = JOY_POVCENTERED


def axis_to_uint16(value):
    clamped = max(-1.0, min(1.0, float(value)))
    return int(round((clamped + 1.0) * 32767.5))


def hat_to_pov(hat):
    return {
        (0, 1): 0,
        (1, 1): 4500,
        (1, 0): 9000,
        (1, -1): 13500,
        (0, -1): 18000,
        (-1, -1): 22500,
        (-1, 0): 27000,
        (-1, 1): 31500,
    }.get(hat, JOY_POVCENTERED)


class ControllerBackend:
    def __init__(self):
        self.direct = None
        self.direct_active = False
        try:
            self.direct = MacHIDControllerBackend(request_access=True)
            write_log(f"IOKit Input Monitoring access={self.direct.access_name}")
        except MacHIDError:
            log_exception("Direct IOKit backend initialization failed")
        write_log(f"SDL_JOYSTICK_HIDAPI={os.environ.get('SDL_JOYSTICK_HIDAPI')}")
        try:
            pygame.display.init()
            pygame.display.set_mode((1, 1), flags=pygame.HIDDEN)
            write_log("pygame hidden display initialized for joystick event pump")
        except pygame.error:
            log_exception("pygame hidden display initialization failed")
        pygame.joystick.init()
        self.joysticks = {}

    def pump_events(self):
        if not pygame.display.get_init():
            return
        try:
            pygame.event.pump()
        except pygame.error:
            pass

    def list_controllers(self):
        if self.direct:
            controllers = self.direct.list_controllers()
            if controllers:
                self.direct_active = True
                return controllers
            if self.direct.access_status != K_IOHID_ACCESS_GRANTED:
                self.direct_active = False
                return []
        self.pump_events()
        self.direct_active = False
        controllers = []
        try:
            count = pygame.joystick.get_count()
            stale_ids = set(self.joysticks) - set(range(count))
            for device_id in stale_ids:
                self.joysticks.pop(device_id, None)
            for device_id in range(count):
                joystick = self.joysticks.get(device_id)
                if joystick is None:
                    joystick = pygame.joystick.Joystick(device_id)
                    joystick.init()
                    self.joysticks[device_id] = joystick
                controllers.append((device_id, joystick.get_name()))
        except pygame.error:
            log_exception("pygame controller enumeration failed")
        return controllers

    def read(self, device_id):
        if self.direct_active and self.direct:
            return self.direct.read(device_id)
        try:
            self.pump_events()
            if device_id >= pygame.joystick.get_count():
                self.joysticks.pop(device_id, None)
                return None
            joystick = self.joysticks.get(device_id)
            if joystick is None:
                joystick = pygame.joystick.Joystick(device_id)
                joystick.init()
                self.joysticks[device_id] = joystick
            axis_count = joystick.get_numaxes()

            def axis_raw(index, default=1.0):
                return axis_to_uint16(joystick.get_axis(index)) if index < axis_count else axis_to_uint16(default)

            buttons = 0
            for index in range(min(MAX_BUTTONS, joystick.get_numbuttons())):
                if joystick.get_button(index):
                    buttons |= 1 << index

            pov = JOY_POVCENTERED
            if joystick.get_numhats() > HAT_INDEX:
                pov = hat_to_pov(joystick.get_hat(HAT_INDEX))

            return ControllerState(
                steering=axis_raw(STEERING_AXIS, 0.0),
                brake_raw=axis_raw(BRAKE_AXIS, 1.0),
                accelerator_raw=axis_raw(ACCELERATOR_AXIS, 1.0),
                buttons=buttons,
                pov=pov,
            )
        except pygame.error:
            log_exception(f"pygame controller read failed for device {device_id}")
            self.joysticks.pop(device_id, None)
            return None

    @property
    def status_message(self):
        if self.direct and self.direct.permission_message:
            return self.direct.permission_message
        if self.direct and self.direct.last_error:
            return self.direct.last_error
        return ""

    def close(self):
        if self.direct:
            self.direct.close()


class ActiveLabel(QLabel):
    def __init__(self, text, compact=False):
        super().__init__(text)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumHeight(34 if compact else 78)
        self.setFont(QFont("Arial", 12, QFont.Bold))
        self.set_active(False)

    def set_active(self, active):
        self.setStyleSheet(
            "QLabel { background: %s; color: %s; border: 1px solid #555; padding: 6px; }"
            % (("#ffd33d", "#111318") if active else ("#292d34", "#aab0ba"))
        )


class SteeringView(QWidget):
    def __init__(self):
        super().__init__()
        self.raw = 32768
        self.setMinimumHeight(205)

    def set_raw(self, raw):
        self.raw = raw
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#171a1f"))
        painter.setRenderHint(QPainter.Antialiasing)
        width = max(self.width(), 1)
        cx, cy, radius = width / 2, 175, min(width * 0.38, 145)
        painter.setPen(QPen(QColor("#343a44"), 14, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(int(cx - radius), int(cy - radius), int(radius * 2), int(radius * 2), 0, 180 * 16)
        normalized = (self.raw - 32767.5) / 32767.5
        angle = math.pi * (1 - (normalized + 1) / 2)
        nx, ny = cx + radius * math.cos(angle), cy - radius * math.sin(angle)
        painter.setPen(QPen(QColor("#42a5f5"), 6, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(int(cx), int(cy), int(nx), int(ny))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#e8edf3"))
        painter.drawEllipse(int(cx - 9), int(cy - 9), 18, 18)
        painter.setPen(QColor("white"))
        painter.setFont(QFont("Menlo", 20, QFont.Bold))
        painter.drawText(0, 18, width, 32, Qt.AlignCenter, f"{normalized * 180:+.1f} deg")
        painter.setPen(QColor("#aeb6c2"))
        painter.setFont(QFont("Menlo", 11))
        painter.drawText(0, 56, width, 20, Qt.AlignCenter, f"Raw: {self.raw}")


class PedalBar(QWidget):
    def __init__(self, color):
        super().__init__()
        self.percent = 0.0
        self.raw = 0
        self.color = QColor(color)
        self.setMinimumHeight(40)

    def set_value(self, percent, raw):
        self.percent = percent
        self.raw = raw
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#252930"))
        painter.fillRect(0, 0, int(self.width() * self.percent / 100), self.height(), self.color)
        painter.setPen(QColor("white"))
        painter.setFont(QFont("Menlo", 11, QFont.Bold))
        painter.drawText(self.rect(), Qt.AlignCenter, f"{self.percent:5.1f}%   Raw: {self.raw}")


class PovView(QWidget):
    def __init__(self):
        super().__init__()
        self.raw = JOY_POVCENTERED
        self.setMinimumSize(190, 165)

    def set_raw(self, raw):
        self.raw = raw
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#171a1f"))
        painter.setRenderHint(QPainter.Antialiasing)
        width, height = self.width(), self.height()
        cx, cy, radius = width / 2, height * 0.42, min(width, height) * 0.27
        active_index = None if self.raw == JOY_POVCENTERED else int((self.raw + 2250) // 4500) % 8
        symbols = ("Up", "UR", "Right", "DR", "Down", "DL", "Left", "UL")
        painter.setFont(QFont("Arial", 12, QFont.Bold))
        for index, symbol in enumerate(symbols):
            angle = math.radians(index * 45 - 90)
            x, y = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
            painter.setPen(QColor("#ffd33d" if index == active_index else "#68707d"))
            painter.drawText(int(x - 24), int(y - 10), 48, 20, Qt.AlignCenter, symbol)
        painter.setPen(QColor("#d5d9e0"))
        angle_text = "Centered" if self.raw == JOY_POVCENTERED else f"{self.raw / 100:.2f} deg"
        painter.setFont(QFont("Menlo", 9, QFont.Bold))
        painter.drawText(0, height - 28, width, 20, Qt.AlignCenter, f"Raw: {self.raw}   Angle: {angle_text}")


def styled_label(size, color, background, family="Arial", bold=False):
    label = QLabel()
    label.setAlignment(Qt.AlignCenter)
    label.setFont(QFont(family, size, QFont.Bold if bold else QFont.Normal))
    label.setStyleSheet(f"QLabel {{ color: {color}; background: {background}; }}")
    return label


class DashboardPanel(QGroupBox):
    """Draws a carlink DashboardView; all values and colours come from the model."""

    BACKGROUND = "#171a1f"
    TILE_BACKGROUND = "#252930"

    def __init__(self):
        super().__init__("Dashboard")
        self.setStyleSheet("QGroupBox { font-weight: bold; }")
        layout = QVBoxLayout(self)
        self.banner = styled_label(16, "white", self.BACKGROUND, bold=True)
        self.banner.setMinimumHeight(34)
        layout.addWidget(self.banner)
        hero = QWidget()
        hero.setStyleSheet(f"background: {self.BACKGROUND};")
        hero_layout = QVBoxLayout(hero)
        self.hero_caption = styled_label(14, "#aeb6c2", self.BACKGROUND)
        self.hero_value = styled_label(72, "white", self.BACKGROUND, family="Menlo", bold=True)
        hero_layout.addWidget(self.hero_caption)
        hero_layout.addWidget(self.hero_value)
        layout.addWidget(hero)
        tile_row = QHBoxLayout()
        self.tiles = []
        for _ in range(5):
            tile = QWidget()
            tile.setStyleSheet(f"background: {self.TILE_BACKGROUND};")
            tile_layout = QVBoxLayout(tile)
            caption = styled_label(11, "#aeb6c2", self.TILE_BACKGROUND)
            value = styled_label(26, "white", self.TILE_BACKGROUND, family="Menlo", bold=True)
            tile_layout.addWidget(caption)
            tile_layout.addWidget(value)
            tile_row.addWidget(tile, 1)
            self.tiles.append((caption, value))
        layout.addLayout(tile_row)
        lamp_grid = QGridLayout()
        self.lamps = []
        for row, lamps in enumerate(dashboard.LAMP_ROWS):
            for column in range(len(lamps)):
                lamp = QLabel()
                lamp.setAlignment(Qt.AlignCenter)
                lamp.setMinimumHeight(40)
                lamp.setFont(QFont("Arial", 10, QFont.Bold))
                lamp_grid.addWidget(lamp, row, column)
                self.lamps.append(lamp)
        layout.addLayout(lamp_grid)
        self.notes = QLabel()
        self.notes.setStyleSheet("color: #aa3333;")
        layout.addWidget(self.notes)
        layout.addStretch(1)

    def render(self, view):
        self.banner.setText(view.banner)
        self.banner.setStyleSheet(
            f"QLabel {{ color: white; background: {view.banner_color or self.BACKGROUND}; }}")
        self.hero_caption.setText(view.hero.caption)
        self.hero_value.setText(view.hero.text)
        for (caption, value), field in zip(self.tiles, view.tiles):
            caption.setText(field.caption)
            value.setText(field.text)
        lamps = [lamp for row in view.lamp_rows for lamp in row]
        for widget, lamp in zip(self.lamps, lamps):
            widget.setText(lamp.label)
            widget.setStyleSheet(
                f"QLabel {{ background: {lamp.color}; color: {lamp.text_color}; border: 1px solid #555; }}")
        self.notes.setText("   ".join(view.notes))


class WheelMonitor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.backend = ControllerBackend()
        self.session = Session.create()
        if self.session.audio_error:
            write_log(f"Sound is off: {self.session.audio_error}")
        self.device_id = None
        self.controller_devices = {}
        self.port_devices = {}
        self.wheel_reading = None
        self.next_controller_refresh = 0.0
        self.shown_view = None
        self.rendered_dashboard = None

        self.setWindowTitle("Racing Wheel Input Monitor")
        self.resize(900, 940)
        self.setMinimumSize(800, 860)
        self.build_ui()
        self.refresh_controllers()
        self.refresh_serial_ports()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(20)

    def group(self, title):
        box = QGroupBox(title)
        box.setStyleSheet("QGroupBox { font-weight: bold; }")
        return box

    def build_ui(self):
        root = QWidget()
        layout = QVBoxLayout(root)
        self.setCentralWidget(root)

        hid = self.group("HID Game Controller")
        hid_layout = QGridLayout(hid)
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Auto select", "Manual select"])
        self.mode_combo.currentTextChanged.connect(self.on_hid_mode_change)
        self.controller_combo = QComboBox()
        self.controller_combo.currentTextChanged.connect(self.on_controller_selected)
        self.refresh_controller_button = QPushButton("Refresh")
        self.refresh_controller_button.clicked.connect(self.refresh_controllers)
        self.status = QLabel("Searching for a device...")
        self.status.setWordWrap(True)
        self.view_button = QPushButton()
        self.view_button.clicked.connect(lambda: self.session.toggle_dashboard())
        hid_layout.addWidget(QLabel("Selection mode"), 0, 0)
        hid_layout.addWidget(self.mode_combo, 0, 1)
        hid_layout.addWidget(QLabel("Device"), 0, 2)
        hid_layout.addWidget(self.controller_combo, 0, 3)
        hid_layout.addWidget(self.refresh_controller_button, 0, 4)
        hid_layout.addWidget(self.status, 1, 0, 1, 4)
        hid_layout.addWidget(self.view_button, 1, 4)
        hid_layout.setColumnStretch(3, 1)
        layout.addWidget(hid)

        serial_box = self.group("Arduino Serial")
        serial_layout = QGridLayout(serial_box)
        self.port_combo = QComboBox()
        self.refresh_port_button = QPushButton("Refresh")
        self.refresh_port_button.clicked.connect(self.refresh_serial_ports)
        self.baud_combo = QComboBox()
        self.baud_combo.addItems(["9600", "19200", "38400", "57600", "115200", "230400"])
        self.baud_combo.setCurrentText("115200")
        self.interval_edit = QLineEdit("20")
        self.interval_edit.setMaximumWidth(64)
        self.serial_button = QPushButton("Connect")
        self.serial_button.clicked.connect(self.toggle_serial)
        self.serial_status = QLabel("Not connected")
        serial_layout.addWidget(QLabel("Port"), 0, 0)
        serial_layout.addWidget(self.port_combo, 0, 1)
        serial_layout.addWidget(self.refresh_port_button, 0, 2)
        serial_layout.addWidget(QLabel("Baudrate"), 0, 3)
        serial_layout.addWidget(self.baud_combo, 0, 4)
        serial_layout.addWidget(QLabel("Interval (ms)"), 0, 5)
        serial_layout.addWidget(self.interval_edit, 0, 6)
        serial_layout.addWidget(self.serial_button, 0, 7)
        serial_layout.addWidget(self.serial_status, 1, 0, 1, 8)
        serial_layout.setColumnStretch(1, 1)
        layout.addWidget(serial_box)

        serial_values = QHBoxLayout()
        tx_box = self.group("Sent values (TX)")
        tx_layout = QVBoxLayout(tx_box)
        self.tx_label = QLabel()
        self.tx_label.setWordWrap(True)
        self.tx_label.setFont(QFont("Menlo", 9))
        tx_layout.addWidget(self.tx_label)
        rx_box = self.group("Received values (RX)")
        rx_layout = QVBoxLayout(rx_box)
        self.rx_label = QLabel()
        self.rx_label.setWordWrap(True)
        self.rx_label.setFont(QFont("Menlo", 9))
        rx_layout.addWidget(self.rx_label)
        serial_values.addWidget(tx_box)
        serial_values.addWidget(rx_box)
        layout.addLayout(serial_values)

        self.wheel_view = QWidget()
        wheel_layout = QVBoxLayout(self.wheel_view)
        wheel_layout.setContentsMargins(0, 0, 0, 0)

        steering_box = self.group("Steering")
        steering_layout = QHBoxLayout(steering_box)
        self.paddle_left = ActiveLabel("Paddle L\nButton 1")
        self.steering = SteeringView()
        self.paddle_right = ActiveLabel("Paddle R\nButton 2")
        steering_layout.addWidget(self.paddle_left)
        steering_layout.addWidget(self.steering, 1)
        steering_layout.addWidget(self.paddle_right)
        wheel_layout.addWidget(steering_box)

        controls = QHBoxLayout()
        self.l2 = ActiveLabel("L2\nButton 10")
        controls.addWidget(self.l2)
        pov_box = self.group("D-pad")
        pov_layout = QVBoxLayout(pov_box)
        self.pov = PovView()
        pov_layout.addWidget(self.pov)
        controls.addWidget(pov_box, 1)
        face_box = self.group("Buttons")
        face_layout = QGridLayout(face_box)
        self.face_buttons = {}
        for number, row, column in ((3, 0, 1), (4, 1, 2), (5, 1, 0), (6, 2, 1)):
            button = ActiveLabel(f"Button {number}", compact=True)
            face_layout.addWidget(button, row, column)
            self.face_buttons[number] = button
        controls.addWidget(face_box, 1)
        self.r2 = ActiveLabel("R2\nButton 9")
        controls.addWidget(self.r2)
        wheel_layout.addLayout(controls)

        center_box = self.group("Center controls")
        center_layout = QHBoxLayout(center_box)
        self.center_buttons = {}
        for text, number in (
            ("L3\nButton 11", 11), ("MODE", None), ("Button 7", 7),
            ("Button 13", 13), ("Button 8", 8), ("Dial", None),
            ("R3\nButton 12", 12),
        ):
            widget = QLabel(text) if number is None else ActiveLabel(text, compact=True)
            widget.setAlignment(Qt.AlignCenter)
            center_layout.addWidget(widget)
            if number is not None:
                self.center_buttons[number] = widget
        wheel_layout.addWidget(center_box)

        pedals = QHBoxLayout()
        self.brake_bar = PedalBar("#e04b4b")
        self.accel_bar = PedalBar("#38b86a")
        brake_box = self.group("Brake (Y axis inverted)")
        brake_layout = QVBoxLayout(brake_box)
        brake_layout.addWidget(self.brake_bar)
        accel_box = self.group("Accelerator (R axis inverted)")
        accel_layout = QVBoxLayout(accel_box)
        accel_layout.addWidget(self.accel_bar)
        pedals.addWidget(brake_box)
        pedals.addWidget(accel_box)
        wheel_layout.addLayout(pedals)

        self.dashboard_panel = DashboardPanel()
        self.views = QStackedWidget()
        self.views.addWidget(self.wheel_view)
        self.views.addWidget(self.dashboard_panel)
        layout.addWidget(self.views, 1)

        footer = QLabel("Copyright © 2026 Jinseong Lee, WCL, INU")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("color: #7a7f88; padding: 4px 0 0 0; font-size: 11px;")
        layout.addWidget(footer)

    def refresh_controllers(self):
        try:
            controllers = self.backend.list_controllers()
        except Exception:
            log_exception("Unexpected controller refresh error")
            self.device_id = None
            self.status.setText("Controller refresh error. See ~/Library/Logs/WheelMonitorMac.log")
            return
        self.controller_devices = {f"Slot {device_id} - {name}": (device_id, name) for device_id, name in controllers}
        self.controller_combo.blockSignals(True)
        self.controller_combo.clear()
        self.controller_combo.addItems(self.controller_devices.keys())
        self.controller_combo.blockSignals(False)
        self.controller_combo.setEnabled(self.mode_combo.currentText() == "Manual select")
        if not controllers:
            self.device_id = None
            self.status.setText(self.backend.status_message or "No game controllers connected")
            self.next_controller_refresh = time.monotonic() + CONTROLLER_REFRESH_SECONDS
            return
        self.connect_controller()

    def refresh_serial_ports(self):
        ports = list(list_ports.comports())
        self.port_devices = {f"{p.device} - {p.description}": p.device for p in ports}
        current = self.port_combo.currentText()
        self.port_combo.clear()
        self.port_combo.addItems(self.port_devices.keys())
        index = self.port_combo.findText(current)
        if index >= 0:
            self.port_combo.setCurrentIndex(index)
        self.serial_status.setText(f"Detected ports: {len(ports)}" if ports else "No serial devices connected")

    def on_hid_mode_change(self):
        self.controller_combo.setEnabled(self.mode_combo.currentText() == "Manual select")
        self.connect_controller()

    def on_controller_selected(self):
        if self.mode_combo.currentText() == "Manual select":
            self.connect_controller()

    def connect_controller(self):
        if not self.controller_devices:
            self.device_id = None
            self.status.setText(self.backend.status_message or "No game controllers connected")
            return
        label = next(iter(self.controller_devices)) if self.mode_combo.currentText() == "Auto select" else self.controller_combo.currentText()
        selected = self.controller_devices.get(label)
        if selected is None:
            self.device_id = None
            self.status.setText("Select a game controller")
            return
        device_id, name = selected
        if self.backend.read(device_id) is None:
            self.device_id = None
            self.status.setText(f"Connection failed: {name} (Slot {device_id})")
            return
        self.device_id = device_id
        backend_name = "IOKit direct" if self.backend.direct_active else "pygame/SDL"
        self.status.setText(f"Connected: {name} ({backend_name}, {self.mode_combo.currentText()})")
        write_log(f"Connected controller: {name} ({backend_name}, id {device_id})")

    def toggle_serial(self):
        if self.session.snapshot().running:
            self.session.disconnect()
            self.serial_button.setText("Connect")
            self.serial_status.setText("Disconnected")
            return
        device = self.port_devices.get(self.port_combo.currentText())
        if not device:
            QMessageBox.warning(self, "Serial", "Select a port to connect.")
            return
        try:
            baud = int(self.baud_combo.currentText())
            interval = int(self.interval_edit.text())
            if baud <= 0 or interval < 1:
                raise ValueError("Baudrate and interval must be positive.")
            self.session.connect(device, baud, interval / 1000)
            self.serial_button.setText("Disconnect")
        except (ValueError, serial.SerialException) as error:
            QMessageBox.critical(self, "Serial connection error", str(error))

    def update_car(self):
        snapshot = self.session.update(self.wheel_reading)
        self.tx_label.setText(dashboard.tx_text(snapshot, LANGUAGE))
        self.rx_label.setText(dashboard.rx_text(snapshot, LANGUAGE))
        if snapshot.running:
            self.serial_status.setText(dashboard.link_status_text(snapshot, LANGUAGE)[0])
        self.show_view(self.session.show_dashboard)
        view = dashboard.build_view(snapshot, LANGUAGE, self.session.audio_error, self.session.log_error)
        if view != self.rendered_dashboard:
            self.rendered_dashboard = view
            self.dashboard_panel.render(view)

    def show_view(self, show_dashboard):
        if show_dashboard == self.shown_view:
            return
        self.shown_view = show_dashboard
        self.view_button.setText(dashboard.view_switch_caption(show_dashboard, LANGUAGE))
        self.views.setCurrentWidget(self.dashboard_panel if show_dashboard else self.wheel_view)

    def poll(self):
        self.wheel_reading = None
        try:
            if self.device_id is not None:
                state = self.backend.read(self.device_id)
                if state is None:
                    self.device_id = None
                    self.status.setText("Device disconnected")
                    self.next_controller_refresh = time.monotonic() + CONTROLLER_REFRESH_SECONDS
                else:
                    brake = (65535 - state.brake_raw) / 65535 * 100
                    accel = (65535 - state.accelerator_raw) / 65535 * 100
                    self.wheel_reading = (
                        state.steering,
                        65535 - state.brake_raw,
                        65535 - state.accelerator_raw,
                        state.buttons & 0x1FFF,
                        state.pov & 0xFFFF,
                    )
                    self.steering.set_raw(state.steering)
                    self.brake_bar.set_value(brake, state.brake_raw)
                    self.accel_bar.set_value(accel, state.accelerator_raw)
                    self.paddle_left.set_active(bool(state.buttons & 1))
                    self.paddle_right.set_active(bool(state.buttons & 2))
                    self.l2.set_active(bool(state.buttons & (1 << 9)))
                    self.r2.set_active(bool(state.buttons & (1 << 8)))
                    for number, widget in self.face_buttons.items():
                        widget.set_active(bool(state.buttons & (1 << (number - 1))))
                    for number, widget in self.center_buttons.items():
                        widget.set_active(bool(state.buttons & (1 << (number - 1))))
                    self.pov.set_raw(state.pov)
            elif time.monotonic() >= self.next_controller_refresh:
                self.refresh_controllers()
            self.update_car()
        except Exception:
            log_exception("Unexpected poll error")
            self.status.setText("Runtime error. See ~/Library/Logs/WheelMonitorMac.log")

    def closeEvent(self, event):
        self.session.close()
        self.backend.close()
        pygame.quit()
        event.accept()


def main():
    def excepthook(exc_type, exc_value, exc_traceback):
        try:
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with LOG_PATH.open("a", encoding="utf-8") as log:
                traceback.print_exception(exc_type, exc_value, exc_traceback, file=log)
        except OSError:
            pass

    sys.excepthook = excepthook
    write_log("WheelMonitorMac Qt safe runtime starting")
    app = QApplication(sys.argv)
    window = WheelMonitor()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
