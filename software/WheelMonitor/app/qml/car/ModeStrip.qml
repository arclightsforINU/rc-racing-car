import QtQuick
import "../components"

// The options of a setting the car owns, the current one in full colour with the two lines under
// it (DESIGN.md rule 4). Read-only: it follows the car and takes no input.
Row {
    id: strip
    property var options: []      // [{ value, label }]
    property var value

    spacing: Theme.gap * 2

    Repeater {
        model: strip.options
        delegate: Item {
            id: option
            required property var modelData
            readonly property bool lit: modelData.value === strip.value
            width: label.implicitWidth
            height: label.implicitHeight + Theme.gap
            Text {
                id: label
                text: option.modelData.label
                color: option.lit ? Theme.text : Theme.textFaint
                font.pixelSize: Theme.body
                Behavior on color { ColorAnimation { duration: Theme.normal } }
            }
            TwoLines {
                anchors.bottom: parent.bottom
                width: parent.width
                opacity: option.lit ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            }
        }
    }
}
