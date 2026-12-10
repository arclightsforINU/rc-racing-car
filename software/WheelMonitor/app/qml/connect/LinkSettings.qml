import QtQuick
import QtQuick.Layouts
import "../components"

// The send interval, read when the link is opened. (The baud rate is fixed: carlink.protocol.SERIAL_BAUD.)
ColumnLayout {
    id: section

    readonly property var txt: backend.strings
    // The interval rule of carlink.settings (5 to 100 ms).
    readonly property int minIntervalMs: 5
    readonly property int maxIntervalMs: 100

    spacing: Theme.gap * 1.5

    RowLayout {
        Layout.fillWidth: true
        Caption { text: section.txt["connect.interval"]; Layout.fillWidth: true }
        Text {
            text: Fmt.num(interval.value) + " " + section.txt["unit.ms"] + ", " + Fmt.num(1000 / interval.value) + " " + section.txt["unit.hz"]
            color: Theme.text
            font.pixelSize: Theme.label + 1
            font.features: { "tnum": 1 }
        }
    }
    AppSlider {
        id: interval
        Layout.fillWidth: true
        from: section.minIntervalMs
        to: section.maxIntervalMs
        stepSize: 1
        value: backend.settings.interval_ms
        // One write per drag: every setSetting rewrites the settings file.
        onPressedChanged: if (!pressed) backend.setSetting("interval_ms", value)
    }

    Text {
        visible: backend.link.running
        text: section.txt["connect.settings.later"]
        color: Theme.textFaint
        font.pixelSize: Theme.label
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
}
