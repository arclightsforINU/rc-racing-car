pragma Singleton
import QtQuick

// Byte groups of the two serial frames, in wire order (carlink/protocol.py, rc_car/status_frame.h).
// `key` names the diag.field.* string, `kind` picks the colour from DiagColors.kinds.
QtObject {
    // The car sends one status frame this often (STATUS_PERIOD_MS in rc_car/settings.h).
    readonly property int statusIntervalMs: 50

    readonly property var control: [
        { key: "start", size: 2, kind: "marker" },
        { key: "steer", size: 2, kind: "value" },
        { key: "brake", size: 2, kind: "value" },
        { key: "accel", size: 2, kind: "value" },
        { key: "buttons", size: 2, kind: "state" },
        { key: "dpad", size: 2, kind: "state" },
        { key: "end", size: 2, kind: "marker" }
    ]
    readonly property var status: [
        { key: "start", size: 2, kind: "marker" },
        { key: "seq", size: 1, kind: "counter" },
        { key: "gear", size: 1, kind: "state" },
        { key: "status", size: 2, kind: "state" },
        { key: "wiper", size: 1, kind: "state" },
        { key: "output", size: 1, kind: "value" },
        { key: "steer", size: 1, kind: "value" },
        { key: "face", size: 1, kind: "state" },
        { key: "speed", size: 2, kind: "value" },
        { key: "front", size: 2, kind: "value" },
        { key: "rear", size: 2, kind: "value" },
        { key: "battery", size: 2, kind: "value" },
        { key: "detail", size: 1, kind: "state" },
        { key: "run", size: 2, kind: "counter" },
        { key: "xor", size: 1, kind: "check" },
        { key: "end", size: 2, kind: "marker" }
    ]
}
