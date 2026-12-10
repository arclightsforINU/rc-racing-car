import QtQuick
import QtQuick.Layouts
import "../components"

// The 16 status bits of the car, bit 0 first (carlink.car_state.Status): a number, a 6 px dot in the
// ISO 2575 colour when the bit is set, and the name. Unset bits stay faint.
GridLayout {
    id: grid
    property int bits: 0
    property bool live: false

    readonly property var tones: ({ green: Theme.green, blue: Theme.blue, amber: Theme.amber, red: Theme.red })
    // [string key, tone] in bit order.
    readonly property var spec: [
        ["diag.bit.ignition", "green"], ["lamp.brake", "red"], ["lamp.headlight", "green"], ["lamp.highBeam", "blue"],
        ["lamp.left", "green"], ["lamp.right", "green"], ["lamp.hazard", "red"], ["lamp.reverse", "green"],
        ["diag.bit.signalLost", "red"], ["diag.bit.emergencyBrake", "red"], ["diag.bit.schoolZone", "amber"],
        ["diag.bit.batteryWarning", "amber"], ["diag.bit.batteryStop", "red"], ["diag.bit.timeWarning", "amber"],
        ["diag.bit.timeStop", "red"], ["diag.bit.sensorFault", "amber"]
    ]

    columns: 4
    columnSpacing: Theme.gap * 3
    rowSpacing: 0

    Repeater {
        model: grid.spec
        delegate: Item {
            id: cell
            required property var modelData
            required property int index
            readonly property bool lit: grid.live && ((grid.bits >> index) & 1) === 1
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            implicitHeight: 36

            RowLayout {
                anchors.fill: parent
                spacing: Theme.gap * 1.5
                Text {
                    text: String(cell.index).padStart(2, "0")
                    color: Theme.textFaint
                    font.family: Theme.mono
                    font.pixelSize: Theme.caption
                    Layout.preferredWidth: 16
                }
                Rectangle {
                    width: 6; height: 6; radius: 3
                    color: cell.lit ? grid.tones[cell.modelData[1]] : "transparent"
                    border.color: cell.lit ? grid.tones[cell.modelData[1]] : Theme.off
                    border.width: cell.lit ? 0 : Theme.hairline
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                Text {
                    text: backend.strings[cell.modelData[0]]
                    color: cell.lit ? Theme.text : Theme.textFaint
                    font.pixelSize: Theme.label + 1
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
            }
        }
    }
}
