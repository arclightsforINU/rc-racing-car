import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../components"

// One option in a list of exclusive choices. The chosen one reads in full colour with the two
// lines at its left.
AbstractButton {
    id: choice
    property string subtitle
    property bool selected: false
    property real titleSize: Theme.heading

    implicitHeight: subtitle !== "" ? 72 : Theme.touch + Theme.gap * 2
    implicitWidth: 320
    focusPolicy: Qt.StrongFocus
    onClicked: Feedback.select()

    background: Item {
        Rectangle {
            anchors.fill: parent
            radius: Theme.radiusSmall
            color: choice.pressed ? Theme.surfacePressed : Theme.surfaceHigh
            opacity: choice.pressed ? 1 : choice.hovered || choice.visualFocus ? 0.6 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.fast } }
        }
        Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: Theme.hairline; color: Theme.stroke }
        TwoLines {
            vertical: true
            height: parent.height - 2 * Theme.gap * 2
            y: Theme.gap * 2
            opacity: choice.selected ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        }
    }
    contentItem: ColumnLayout {
        spacing: 2
        Item { Layout.fillHeight: true }
        Text {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.pad
            text: choice.text
            color: choice.selected ? Theme.text : Theme.textDim
            font.pixelSize: choice.titleSize
            font.weight: Font.Light
            elide: Text.ElideRight
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        Text {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.pad
            visible: choice.subtitle !== ""
            text: choice.subtitle
            color: Theme.textFaint
            font.pixelSize: Theme.label
            elide: Text.ElideRight
        }
        Item { Layout.fillHeight: true }
    }
}
