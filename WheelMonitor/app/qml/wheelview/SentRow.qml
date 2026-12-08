import QtQuick
import QtQuick.Layouts
import "../components"

// What the car receives now: the control frame the link is sending (backend.link.controls:
// steering, brake, accelerator, buttons, D-pad). Without the right to drive it is all neutral.
Disclosure {
    id: row
    readonly property var txt: backend.strings
    readonly property var link: backend.link
    readonly property bool sending: link.running
    readonly property bool mayDrive: backend.session.mayDrive === true
    readonly property var controls: link.controls
    readonly property int full: 0xFFFF
    readonly property int centre: 0x8000
    readonly property int buttonCount: 13
    readonly property int released: 0xFFFF
    readonly property real steeringPct: (controls[0] - centre) * 100 / (full - centre)
    readonly property real brakePct: controls[1] * 100 / full
    readonly property real accelPct: controls[2] * 100 / full
    readonly property var pressedButtons: {
        var list = []
        for (var n = 1; n <= buttonCount; ++n)
            if (controls[3] & (1 << (n - 1))) list.push(n)
        return list
    }

    label: txt["wheel.panel.car"]
    summary: !sending ? txt["wheel.car.notConnected"] : mayDrive ? txt["wheel.car.live"] : txt["wheel.car.neutralShort"]
    summaryColor: !sending ? Theme.textFaint : mayDrive ? Theme.green : Theme.amber

    component BarLine: RowLayout {
        property string name
        property string value
        default property alias bar: slot.data
        Layout.fillWidth: true
        spacing: Theme.gap * 2
        Text { text: parent.name; color: Theme.textDim; font.pixelSize: Theme.body; Layout.preferredWidth: 110 }
        Item { id: slot; Layout.fillWidth: true; Layout.preferredHeight: 20 }
        Text {
            text: parent.value
            color: Theme.text
            font.pixelSize: Theme.body
            font.features: { "tnum": 1 }
            horizontalAlignment: Text.AlignRight
            Layout.preferredWidth: 64
        }
    }

    ColumnLayout {
        spacing: Theme.gap
        Text {
            visible: !row.sending
            text: txt["wheel.car.idle"]
            color: Theme.textDim
            font.pixelSize: Theme.body
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
        BarLine {
            visible: row.sending
            name: txt["wheel.panel.steering"]
            value: Fmt.signed(row.steeringPct, 0) + " %"
            BipolarBar { anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter } value: row.steeringPct }
        }
        BarLine {
            visible: row.sending
            name: txt["wheel.brake"]
            value: Fmt.num(row.brakePct) + " %"
            LevelBar { anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter } fraction: row.brakePct / 100 }
        }
        BarLine {
            visible: row.sending
            name: txt["wheel.accel"]
            value: Fmt.num(row.accelPct) + " %"
            LevelBar { anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter } fraction: row.accelPct / 100 }
        }
        DetailLine {
            visible: row.sending
            label: txt["wheel.panel.buttons"]
            value: row.pressedButtons.length > 0 ? row.pressedButtons.join("  ") : txt["wheel.car.none"]
            tone: row.pressedButtons.length > 0 ? Theme.accent : Theme.textFaint
        }
        DetailLine {
            visible: row.sending
            label: txt["wheel.panel.dpad"]
            value: row.controls[4] === row.released ? txt["wheel.dpad.centre"] : Fmt.num(row.controls[4] / 100, 1) + "\u00B0"
            tone: row.controls[4] === row.released ? Theme.textFaint : Theme.text
        }
    }
}
