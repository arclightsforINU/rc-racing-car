"""Writes the icon singletons in app/qml/components from open icon sets:

    python tools/icons.py LUCIDE_DIR TABLER_DIR MDI_DIR

Icons.qml: stroked UI icons, Lucide (ISC) with the few gaps filled from Tabler (MIT); both draw in a
24x24 box with 2 px round strokes, so they read as one family. Telltales.qml: filled vehicle
telltales from Material Design Icons (Apache-2.0), the way clusters draw warning lamps solid while
controls stay outlined. Each value is one SVG path; circles, lines, rects and polylines become path
commands so QML can draw and tint them with QtQuick.Shapes. Licence texts sit next to the output.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LUCIDE = [
    "activity", "arrow-left", "arrow-right", "arrow-up-down", "audio-waveform", "battery-full",
    "battery-low", "battery-warning", "bell", "bluetooth", "cable", "camera", "camera-off", "car",
    "car-front", "chart-line", "check", "chevron-down", "chevron-left", "chevron-right", "chevron-up",
    "circle-alert", "circle-check", "circle-dot", "circle-gauge", "circle-help", "circle-parking",
    "circle-x", "clock", "copy", "cpu", "delete", "disc-3", "download", "external-link", "eye",
    "fast-forward", "file-text", "flag", "folder-open", "gamepad-2", "gauge", "gauge-circle", "hand",
    "history", "hourglass", "info", "key-round", "keyboard", "languages", "list", "lock", "lock-open",
    "log-in", "log-out", "map-pin", "maximize", "monitor", "moon", "mouse-pointer-click", "move-horizontal",
    "octagon-alert", "octagon-x", "pause", "pencil", "play", "plug", "power", "radar", "radio-tower",
    "refresh-cw", "rotate-ccw", "ruler", "scan-face", "school", "scroll-text", "settings", "shield-check",
    "signal", "signal-high", "signal-low", "signal-medium", "signal-zero", "siren", "skip-back",
    "skip-forward", "sliders-horizontal", "sparkles", "square-parking", "sun", "sun-moon", "timer",
    "timer-off", "trash-2", "triangle-alert", "usb", "user", "user-check", "user-plus", "user-round",
    "users", "video", "video-off", "volume-2", "volume-x", "wifi-off", "x", "zap"
]
TABLER = ["automatic-gearbox", "dialpad", "face-id", "fingerprint-scan", "steering-wheel", "wiper", "wiper-wash"]
# QML name -> MDI file. Colours are chosen where they are shown (ISO 2575 meanings), not here.
TELLTALES = {
    "lowBeam": "car-light-dimmed", "highBeam": "car-light-high", "fog": "car-light-fog",
    "turnLeft": "arrow-left-bold", "turnRight": "arrow-right-bold", "hazard": "hazard-lights",
    "brakeWarning": "car-brake-alert", "battery": "car-battery", "wiper": "wiper", "wiperWash": "wiper-wash",
    "signalLost": "remote-off", "noResponse": "access-point-off", "timer": "timer-alert",
    "school": "human-male-child", "rearSonar": "radar", "ignition": "car-key", "park": "alpha-p-circle",
    "parkOutline": "alpha-p-circle-outline", "carBack": "car-back", "speedometer": "speedometer",
}
# Names that are JavaScript keywords, which QML refuses as property names.
RENAMED = {"delete": "backspace"}
NUMBER = r"-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?"


def _f(value: str) -> float:
    return float(value)


def _circle(cx: float, cy: float, rx: float, ry: float) -> str:
    return f"M{cx - rx} {cy}a{rx} {ry} 0 1 0 {2 * rx} 0a{rx} {ry} 0 1 0 {-2 * rx} 0z"


def _absolute_start(d: str) -> str:
    """Joined into one path, a leading relative moveto would move from the previous element's end.
    SVG reads it as absolute, and the pairs after it as relative linetos, so spell both out."""
    d = d.strip()
    match = re.match(rf"m\s*({NUMBER})[\s,]*({NUMBER})\s*,?\s*(.*)$", d, re.S)
    if not match:
        return d
    x, y, rest = match.groups()
    if re.match(r"[-.\d]", rest):
        rest = "l" + rest
    return f"M{x} {y}{rest}"


def element_path(el: ET.Element) -> str:
    tag, a = el.tag.split("}")[-1], el.attrib
    if tag == "path":
        return _absolute_start(a["d"])
    if tag == "circle":
        return _circle(_f(a["cx"]), _f(a["cy"]), _f(a["r"]), _f(a["r"]))
    if tag == "ellipse":
        return _circle(_f(a["cx"]), _f(a["cy"]), _f(a["rx"]), _f(a["ry"]))
    if tag == "line":
        return f"M{a['x1']} {a['y1']}L{a['x2']} {a['y2']}"
    if tag in ("polyline", "polygon"):
        points = re.findall(NUMBER, a["points"])
        pairs = [f"{points[i]} {points[i + 1]}" for i in range(0, len(points), 2)]
        return "M" + "L".join(pairs) + ("z" if tag == "polygon" else "")
    if tag == "rect":
        x, y, w, h = (_f(a.get(k, "0")) for k in ("x", "y", "width", "height"))
        r = min(_f(a.get("rx", a.get("ry", "0"))), w / 2, h / 2)
        if r == 0:
            return f"M{x} {y}h{w}v{h}h{-w}z"
        return (f"M{x + r} {y}h{w - 2 * r}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r}a{r} {r} 0 0 1 {-r} {r}"
                f"h{-(w - 2 * r)}a{r} {r} 0 0 1 {-r} {-r}v{-(h - 2 * r)}a{r} {r} 0 0 1 {r} {-r}z")
    raise ValueError(f"unsupported SVG element {tag}")


def icon_path(svg: Path) -> str:
    root = ET.parse(svg).getroot()
    shapes = [el for el in root.iter() if el is not root and el.attrib.get("stroke") != "none"]
    return " ".join(element_path(el) for el in shapes)


def camel(name: str) -> str:
    name = RENAMED.get(name, name)
    head, *rest = name.split("-")
    return head + "".join(part.capitalize() if not part[0].isdigit() else part for part in rest)


def write(out: Path, header: str, entries) -> None:
    lines = [f"// Generated by tools/icons.py. {header}", "pragma Singleton", "import QtQuick", "", "QtObject {"]
    lines += [f'    readonly property string {name}: "{path}"' for name, path in entries]
    lines.append("}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(lucide: Path, tabler: Path, mdi: Path, out_dir: Path) -> None:
    stroked = [(camel(n), icon_path(lucide / f"{n}.svg")) for n in LUCIDE]
    stroked += [(camel(n), icon_path(tabler / f"{n}.svg")) for n in TABLER]
    write(out_dir / "Icons.qml", "Lucide (ISC) and Tabler (MIT) icons, see LICENSE-lucide.txt and "
          "LICENSE-tabler.txt. Stroked 2 units wide with round caps and joins in a 24x24 box.", stroked)
    filled = [(name, icon_path(mdi / f"{file}.svg")) for name, file in TELLTALES.items()]
    write(out_dir / "Telltales.qml", "Material Design Icons (Apache-2.0), see LICENSE-mdi.txt. "
          "Filled shapes in a 24x24 box.", filled)
    for name, folder in (("lucide", lucide), ("tabler", tabler), ("mdi", mdi)):
        (out_dir / f"LICENSE-{name}.txt").write_bytes((folder / "LICENSE").read_bytes())


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    main(*(Path(arg) for arg in sys.argv[1:4]), root / "app" / "qml" / "components")
