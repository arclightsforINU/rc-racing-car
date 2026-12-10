import QtQuick
import "../components"

// A measured rate against the rate it should have. Green from 90 % of the target, amber from 60 %.
Item {
    id: meter
    property string label
    property real rate: 0
    property real target: 1
    property bool active: false

    readonly property real ratio: target > 0 ? Math.min(rate / target, 1) : 0
    readonly property color tone: ratio >= 0.9 ? Theme.green : ratio >= 0.6 ? Theme.amber : Theme.red

    implicitWidth: 180
    implicitHeight: caption.implicitHeight + value.implicitHeight + 18

    Caption { id: caption; text: meter.label; width: parent.width }
    Row {
        id: value
        anchors { top: caption.bottom; topMargin: 6 }
        spacing: 6
        Text {
            id: number
            text: meter.active ? Fmt.num(meter.rate, 1) : Fmt.none
            color: meter.active ? Theme.text : Theme.textFaint
            font.pixelSize: Theme.title + 6
            font.weight: Theme.weightDisplay
            font.features: { "tnum": 1 }
        }
        Text {
            visible: meter.active
            anchors.baseline: number.baseline
            text: backend.strings["unit.hz"] + " / " + Fmt.num(meter.target)
            color: Theme.textFaint
            font.pixelSize: Theme.label
        }
    }
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 2
        color: Theme.off
        Rectangle {
            width: meter.active ? parent.width * meter.ratio : 0
            height: parent.height
            color: meter.tone
            Behavior on width { SmoothedAnimation { velocity: 400 } }
            Behavior on color { ColorAnimation { duration: Theme.normal } }
        }
    }
}
