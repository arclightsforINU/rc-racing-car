import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property var settings: backend.settings
    readonly property int valueWidth: 72
    spacing: 0

    SettingRow {
        title: section.txt["settings.interval"]
        hint: section.txt["settings.interval.hint"]
        divider: false
        AppSlider {
            id: interval
            from: 10; to: 100; stepSize: 5
            snapMode: Slider.SnapAlways
            value: section.settings.interval_ms
            onMoved: backend.setSetting("interval_ms", value)
        }
        Text {
            width: section.valueWidth
            anchors.verticalCenter: parent.verticalCenter
            horizontalAlignment: Text.AlignRight
            text: Math.round(interval.value) + " " + section.txt["unit.ms"]
            color: Theme.text
            font.pixelSize: Theme.body
            font.features: { "tnum": 1 }
        }
    }
    Text {
        Layout.topMargin: Theme.gap * 2
        text: section.txt["settings.connection.note"]
        color: Theme.textDim
        font.pixelSize: Theme.label
    }
}
