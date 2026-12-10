import QtQuick
import QtQuick.Layouts

// A label and its value on one line, inside an opened row.
RowLayout {
    property string label
    property string value
    property color tone: Theme.text
    property bool mono: false

    Layout.fillWidth: true
    spacing: Theme.gap * 2

    Text { text: parent.label; color: Theme.textDim; font.pixelSize: Theme.body; Layout.fillWidth: true; elide: Text.ElideRight }
    Text {
        text: parent.value
        color: parent.tone
        font.pixelSize: Theme.body
        font.family: parent.mono ? Theme.mono : Theme.font
        font.features: { "tnum": 1 }
    }
}
