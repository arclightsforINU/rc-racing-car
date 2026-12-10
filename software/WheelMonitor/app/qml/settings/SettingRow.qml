import QtQuick
import QtQuick.Layouts
import "../components"

// One setting on one line: title, a short dim explanation, the control at the right (`control`),
// a hairline below. A disabled row is dimmed.
Item {
    id: row
    property string title
    property string hint: ""
    property bool divider: true
    default property alias control: slot.data

    Layout.fillWidth: true
    opacity: enabled ? 1 : 0.38
    implicitHeight: Math.max(Theme.touch, layout.implicitHeight) + Theme.gap * 2

    RowLayout {
        id: layout
        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
        spacing: Theme.pad
        Text {
            text: row.title
            color: Theme.text
            font.pixelSize: Theme.body
            Layout.alignment: Qt.AlignVCenter
        }
        Text {
            text: row.hint
            color: Theme.textDim
            font.pixelSize: Theme.label
            elide: Text.ElideRight
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
        }
        Row { id: slot; spacing: Theme.pad * 0.75; Layout.alignment: Qt.AlignVCenter }
    }
    Rectangle {
        visible: row.divider
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: Theme.hairline
        color: Theme.stroke
    }
}
