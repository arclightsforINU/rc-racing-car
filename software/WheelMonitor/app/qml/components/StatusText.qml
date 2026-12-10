import QtQuick

// A status as coloured words behind a small dot, never a filled pill (DESIGN.md rule 7).
Row {
    id: status
    property string text
    property color tone: Theme.textDim
    property int size: Theme.label
    readonly property int dotSize: 6

    spacing: Theme.gap

    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        width: status.dotSize; height: status.dotSize
        radius: status.dotSize / 2
        color: status.tone
    }
    Text {
        text: status.text
        color: status.tone
        font.pixelSize: status.size
    }
}
