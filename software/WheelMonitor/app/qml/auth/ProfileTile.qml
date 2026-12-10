import QtQuick
import "../components"

// One profile on the lock screen: a monogram, the name and a quiet line under it. The profile
// under the wheel cursor is selected (copper ring and two lines).
Item {
    id: tile
    property string name
    property string subtitle
    property int colorIndex: 0
    property bool guest: false
    property bool focused: false
    signal chosen()

    readonly property int monogramSize: 80

    implicitWidth: 160
    implicitHeight: 196

    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { id: tap; onTapped: tile.chosen() }

    Rectangle {
        anchors.fill: parent
        radius: Theme.radiusSmall
        color: tap.pressed ? Theme.surfacePressed : Theme.surfaceHigh
        opacity: tap.pressed ? 1 : hover.hovered ? 0.6 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }

    Column {
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 24 }
        width: parent.width - 2 * Theme.pad
        spacing: Theme.gap

        Item {
            width: parent.width; height: tile.monogramSize + 2 * Theme.gap
            Avatar {
                anchors.centerIn: parent
                size: tile.monogramSize
                name: tile.name
                colorIndex: tile.colorIndex
                guest: tile.guest
                selected: tile.focused
            }
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: tile.name
            color: hover.hovered || tile.focused ? Theme.text : Theme.textDim
            font.pixelSize: Theme.body
            font.weight: Font.Medium
            elide: Text.ElideRight
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: tile.subtitle
            color: Theme.textFaint
            font.pixelSize: Theme.label
            elide: Text.ElideRight
        }
        TwoLines {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 24
            opacity: tile.focused ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        }
    }
}
