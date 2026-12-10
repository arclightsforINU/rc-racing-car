import QtQuick
import "../components"

// Three bars that light at 20, 50 and 80 % link quality (the status bar draws the same bars smaller).
Row {
    id: bars
    property real quality: 0
    property bool active: false

    readonly property var thresholds: [20, 50, 80]
    readonly property color litColor: quality >= thresholds[2] ? Theme.green : Theme.amber

    spacing: 3
    Repeater {
        model: bars.thresholds
        delegate: Rectangle {
            required property int modelData
            required property int index
            width: 4
            height: 12 + index * 8
            anchors.bottom: parent.bottom
            color: bars.active && bars.quality >= modelData ? bars.litColor : Theme.off
            Behavior on color { ColorAnimation { duration: Theme.normal } }
        }
    }
}
