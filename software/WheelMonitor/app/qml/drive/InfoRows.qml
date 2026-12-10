import QtQuick
import "../components"

// Quiet label-left, value-right lines for the trip and car status views. rows: [{ label, text, tone }].
Column {
    id: list
    property var rows: []
    spacing: Theme.gap

    Repeater {
        model: list.rows
        delegate: Item {
            required property var modelData
            width: list.width
            height: Math.max(name.implicitHeight, value.implicitHeight)
            Text {
                id: name
                anchors { left: parent.left; right: value.left; rightMargin: Theme.gap; verticalCenter: parent.verticalCenter }
                text: modelData.label
                color: Theme.textFaint
                font.pixelSize: Theme.body
                elide: Text.ElideRight
            }
            Text {
                id: value
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                text: modelData.text
                color: modelData.tone || Theme.text
                font.pixelSize: Theme.body
                font.features: { "tnum": 1 }
            }
        }
    }
}
