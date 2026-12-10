import QtQuick
import QtQuick.Layouts
import "../components"

// The answer to "is the wheel working?": the wheel itself turning, the steering in large numerals,
// and the two pedals as thin lines. Everything else about the wheel is in the rows below.
RowLayout {
    id: hero
    readonly property var txt: backend.strings
    readonly property var wheel: backend.wheel
    property real size: 300
    readonly property real textMinWidth: 300
    readonly property real statusHeight: Theme.title * 1.4 + Theme.gap + 2 * Theme.body * 1.4
    readonly property var pct: wheel.present ? wheel.steeringPct : null

    spacing: Theme.margin * 2

    WheelGraphic {
        Layout.preferredWidth: hero.size
        Layout.preferredHeight: hero.size
        Layout.alignment: Qt.AlignTop
        pct: hero.pct
    }
    ColumnLayout {
        Layout.alignment: Qt.AlignTop
        Layout.fillWidth: true
        Layout.minimumWidth: hero.textMinWidth
        spacing: Theme.gap * 3
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: hero.statusHeight     // room for two lines, so the steering below does not move
            spacing: Theme.gap
            StatusText {
                text: txt[wheel.present ? "wheel.status.working" : "wheel.status.none"]
                tone: wheel.present ? Theme.green : Theme.textDim
                size: Theme.title
            }
            Text {
                text: wheel.present ? wheel.name : txt["wheel.device.none"]
                color: Theme.textDim
                font.pixelSize: Theme.body
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: Theme.gap
            Caption { text: txt["wheel.panel.steering"] }
            Readout {
                value: Fmt.signed(hero.pct, 1)
                unit: txt["unit.pct"]
                size: Theme.display
                weight: Theme.weightDisplay
            }
            BipolarBar { Layout.fillWidth: true; value: hero.pct }
        }
    }
    RowLayout {
        Layout.alignment: Qt.AlignTop | Qt.AlignRight
        spacing: Theme.margin
        PedalBar {
            label: txt["wheel.brake"]
            pct: wheel.present ? wheel.brakePct : null
            barHeight: hero.size * 0.7
        }
        PedalBar {
            label: txt["wheel.accel"]
            pct: wheel.present ? wheel.accelPct : null
            barHeight: hero.size * 0.7
        }
    }
}
