import QtQuick

// A thin horizontal line filled from the left; `fraction` is 0..1.
Item {
    id: bar
    property real fraction: 0
    property color tone: Theme.accent

    implicitHeight: 2
    implicitWidth: 120

    Rectangle { anchors.fill: parent; color: Theme.strokeStrong }
    Rectangle {
        width: parent.width * Math.max(0, Math.min(1, bar.fraction))
        height: parent.height
        color: bar.tone
        Behavior on width { SmoothedAnimation { velocity: 600; duration: Theme.normal } }
    }
}
