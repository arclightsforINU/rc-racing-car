import QtQuick
import QtQuick.Layouts
import "../components"

// The name of a chart channel with a colour key per line: items [{ label, color }]; a transparent
// colour leaves the key out.
RowLayout {
    id: header
    property var items: []
    spacing: Theme.pad
    Repeater {
        model: header.items
        delegate: Row {
            required property var modelData
            spacing: Theme.gap
            Rectangle {
                visible: modelData.color.a > 0
                width: 16; height: 2
                anchors.verticalCenter: parent.verticalCenter
                color: modelData.color
            }
            Text {
                text: modelData.label
                color: Theme.textDim
                font.pixelSize: Theme.label
            }
        }
    }
}
