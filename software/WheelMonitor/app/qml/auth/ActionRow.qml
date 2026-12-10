import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// One action in a list: text on a faint hover wash. `danger` reads red.
AbstractButton {
    id: action
    property bool danger: false
    property alias trailing: trailingRow.data

    implicitHeight: Theme.touch
    implicitWidth: 240
    focusPolicy: Qt.StrongFocus
    opacity: enabled ? 1 : 0.4
    onClicked: Feedback.tap()

    background: Rectangle {
        radius: Theme.radiusSmall
        color: action.pressed ? Theme.surfacePressed : Theme.surfaceHigh
        opacity: action.pressed ? 1 : action.hovered || action.visualFocus ? 0.7 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }
    contentItem: RowLayout {
        spacing: Theme.gap
        Text {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.gap
            text: action.text
            color: action.danger ? Theme.red : action.hovered ? Theme.text : Theme.textDim
            font.pixelSize: Theme.body
            elide: Text.ElideRight
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        Row { id: trailingRow; spacing: Theme.gap; Layout.rightMargin: Theme.gap }
    }
}
