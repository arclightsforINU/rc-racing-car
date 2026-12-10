import QtQuick
import "../components"

// A 2 px bar showing a 0-1 fraction, or a -1..1 deflection from the centre when `centred`.
Item {
    id: meter
    property real value: 0
    property bool centred: false
    property bool active: false
    property color tone: Theme.accent

    readonly property real fraction: active ? Math.max(centred ? -1 : 0, Math.min(1, value)) : 0

    implicitHeight: 2

    Rectangle { anchors.fill: parent; color: Theme.off }
    Rectangle {
        x: meter.centred ? parent.width / 2 + Math.min(0, meter.fraction) * parent.width / 2 : 0
        width: Math.abs(meter.fraction) * (meter.centred ? parent.width / 2 : parent.width)
        height: parent.height
        color: meter.tone
        Behavior on x { SmoothedAnimation { velocity: 600 } }
        Behavior on width { SmoothedAnimation { velocity: 600 } }
    }
    Rectangle {
        visible: meter.centred
        anchors.horizontalCenter: parent.horizontalCenter
        width: Theme.hairline
        height: 10
        y: -4
        color: Theme.strokeStrong
    }
}
