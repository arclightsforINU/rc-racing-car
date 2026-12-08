import QtQuick
import QtQuick.Layouts

// Something the user has to know, in the colour of its meaning: a line of that colour, then words.
Item {
    id: notice
    property color tone: Theme.amber
    property string title
    property string text

    implicitHeight: column.implicitHeight
    implicitWidth: 280

    Rectangle { width: 2; height: parent.height; color: notice.tone }
    ColumnLayout {
        id: column
        anchors { left: parent.left; right: parent.right; leftMargin: Theme.gap * 2 }
        spacing: Theme.gap / 2
        Text {
            visible: notice.title !== ""
            text: notice.title
            color: notice.tone
            font.pixelSize: Theme.body
            font.weight: Theme.weightLabel
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Text {
            visible: notice.text !== ""
            text: notice.text
            color: Theme.textDim
            font.pixelSize: Theme.body
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
    }
}
