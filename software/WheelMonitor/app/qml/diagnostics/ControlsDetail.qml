import QtQuick
import QtQuick.Layouts
import "../components"

// The five values of the control frame being sent: steering, brake, accelerator, buttons, D-pad.
ColumnLayout {
    id: section

    readonly property var txt: backend.strings
    readonly property bool active: backend.link.running
    readonly property var controls: backend.link.controls

    readonly property real u16Max: 65535
    readonly property real steerCentre: 32768
    readonly property int buttonCount: 13
    // D-pad angle in hundredths of a degree; this value means centred (carlink.protocol.NEUTRAL_CONTROLS).
    readonly property int dpadCentred: 0xFFFF
    readonly property real dpadAngle: active && controls[4] !== dpadCentred ? controls[4] / 100 : -1
    // Each direction is lit within 45 degrees of its centre, so a diagonal lights two.
    readonly property var directions: [
        { icon: Icons.chevronUp, centre: 0 },
        { icon: Icons.chevronRight, centre: 90 },
        { icon: Icons.chevronDown, centre: 180 },
        { icon: Icons.chevronLeft, centre: 270 }
    ]
    readonly property var bars: [
        { key: "steer", index: 0, centred: true, tone: DiagColors.slate },
        { key: "brake", index: 1, centred: false, tone: DiagColors.mauve },
        { key: "accel", index: 2, centred: false, tone: Theme.accent }
    ]

    function inDirection(angle, centre) {
        if (angle < 0) return false
        const apart = Math.abs(angle - centre) % 360
        return Math.min(apart, 360 - apart) <= 45
    }
    function bitSet(value, bit) { return active && ((value >> bit) & 1) === 1 }

    spacing: 0

    Repeater {
        model: section.bars
        delegate: ControlLine {
            id: bar
            required property var modelData
            label: section.txt["diag.field." + modelData.key]
            value: section.active ? Fmt.num(section.controls[modelData.index]) : Fmt.none
            active: section.active
            Layout.fillWidth: true
            BarMeter {
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
                centred: bar.modelData.centred
                active: section.active
                tone: bar.modelData.tone
                value: bar.modelData.centred ? (section.controls[bar.modelData.index] - section.steerCentre) / section.steerCentre
                                             : section.controls[bar.modelData.index] / section.u16Max
            }
        }
    }

    ControlLine {
        label: section.txt["diag.field.buttons"]
        Layout.fillWidth: true
        Row {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 2
            Repeater {
                model: section.buttonCount
                delegate: Item {
                    id: button
                    required property int index
                    readonly property bool lit: section.bitSet(section.controls[3], index)
                    width: 28; height: 24
                    Text {
                        anchors.centerIn: parent
                        text: button.index + 1
                        color: button.lit ? Theme.accent : Theme.textFaint
                        font.family: Theme.mono
                        font.pixelSize: Theme.label
                        font.weight: button.lit ? Font.Medium : Font.Normal
                    }
                    Rectangle {
                        anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
                        width: 14; height: Theme.hairline
                        color: Theme.accent
                        visible: button.lit
                    }
                }
            }
        }
    }

    ControlLine {
        label: section.txt["diag.field.dpad"]
        value: !section.active ? Fmt.none : section.dpadAngle < 0 ? section.txt["diag.ctl.centre"] : Fmt.num(section.dpadAngle, 0) + "°"
        active: section.active
        Layout.fillWidth: true
        Row {
            anchors.verticalCenter: parent.verticalCenter
            spacing: Theme.gap * 2
            Repeater {
                model: section.directions
                delegate: Icon {
                    required property var modelData
                    path: modelData.icon
                    size: 18
                    strokeWidth: 1.5
                    color: section.inDirection(section.dpadAngle, modelData.centre) ? Theme.accent : Theme.off
                }
            }
        }
    }
}
