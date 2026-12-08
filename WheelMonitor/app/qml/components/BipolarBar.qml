import QtQuick

// A -100..100 percent line that grows from the centre. `markAt` draws a tick (in `markTone`) where the car's
// cap, or any second value, sits; NaN draws none. A missing value (null) leaves the line empty.
Item {
    id: bar
    property var value: null
    property real markAt: NaN
    property color tone: Theme.accent
    property color markTone: Theme.text

    readonly property real shown: value === null || value === undefined ? 0 : Math.max(-100, Math.min(100, value))
    readonly property real half: width / 2
    readonly property int lineHeight: 2
    readonly property int tickHeight: 16

    implicitHeight: tickHeight
    implicitWidth: 200

    Rectangle {
        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
        height: bar.lineHeight
        color: Theme.strokeStrong
    }
    Rectangle {
        property real smooth: bar.shown
        Behavior on smooth { SmoothedAnimation { velocity: 400; duration: Theme.normal } }
        visible: bar.value !== null && bar.value !== undefined
        x: bar.half + Math.min(0, smooth) / 100 * bar.half
        width: Math.abs(smooth) / 100 * bar.half
        anchors.verticalCenter: parent.verticalCenter
        height: bar.lineHeight
        color: bar.tone
    }
    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        x: bar.half
        width: Theme.hairline
        height: bar.tickHeight
        color: Theme.textFaint
    }
    Rectangle {
        visible: !isNaN(bar.markAt)
        anchors.verticalCenter: parent.verticalCenter
        x: bar.half + bar.markAt / 100 * bar.half
        width: Theme.hairline
        height: bar.tickHeight
        color: bar.markTone
    }
}
