import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../components"

// A choice of screen theme with a small drawing of it. The drawing uses fixed colours: it shows
// a theme that is not the one currently applied. Two palettes split the drawing down the middle.
AbstractButton {
    id: card
    property string hint
    property bool selected: false
    property var palettes: []
    readonly property real drawingHeight: 96

    implicitHeight: drawingHeight + 96
    focusPolicy: Qt.StrongFocus
    onClicked: Feedback.select()

    background: Rectangle {
        radius: Theme.radiusSmall
        color: card.pressed ? Theme.surfacePressed : Theme.surfaceHigh
        opacity: card.pressed ? 1 : card.hovered || card.visualFocus ? 0.6 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        Rectangle {
            id: frame
            Layout.fillWidth: true
            Layout.preferredHeight: card.drawingHeight
            Layout.margins: Theme.gap
            radius: Theme.radiusSmall
            color: "transparent"
            border.color: card.selected ? Theme.accent : Theme.stroke
            border.width: Theme.hairline
            clip: true
            Row {
                anchors { fill: parent; margins: Theme.hairline }
                Repeater {
                    model: card.palettes
                    delegate: Item {
                        id: half
                        required property var modelData
                        required property int index
                        width: parent.width / card.palettes.length
                        height: parent.height
                        clip: true
                        Item {
                            x: -half.index * half.width
                            width: frame.width; height: frame.height
                            Rectangle { anchors.fill: parent; color: half.modelData.bg }
                            Rectangle { x: 14; y: 16; width: parent.width * 0.5; height: 4; color: half.modelData.text }
                            Rectangle { x: 14; y: 28; width: parent.width * 0.3; height: 2; color: half.modelData.line }
                            Rectangle { x: 14; y: 40; width: parent.width * 0.4; height: 2; color: half.modelData.line }
                            Rectangle { x: 14; y: 56; width: 24; height: 2; color: half.modelData.accent }
                            Rectangle { x: 14; y: 60; width: 24; height: 2; color: half.modelData.accent }
                        }
                    }
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.gap
            Layout.rightMargin: Theme.gap
            spacing: 2
            Text {
                text: card.text
                color: card.selected ? Theme.text : Theme.textDim
                font.pixelSize: Theme.body
                font.weight: Font.Medium
            }
            Text {
                Layout.fillWidth: true
                visible: card.hint !== ""
                text: card.hint
                color: Theme.textFaint
                font.pixelSize: Theme.label
                wrapMode: Text.WordWrap
            }
            TwoLines {
                Layout.topMargin: Theme.gap
                width: 24
                opacity: card.selected ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
