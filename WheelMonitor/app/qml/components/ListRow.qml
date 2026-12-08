import QtQuick
import QtQuick.Layouts

// A tappable row in a list: an optional plain icon, title, optional subtitle, and trailing items
// (`trailing`). Rows are separated by hairlines, not drawn as cards; `selected` is marked with a
// vertical TwoLines at the left edge, like the active page in the nav rail.
Rectangle {
    id: row
    property string iconPath: ""
    property color iconTint: Theme.textDim
    property string title
    property string subtitle: ""
    property bool interactive: true
    property bool selected: false
    property bool separator: true
    property alias trailing: trailingRow.data
    signal tapped()

    implicitHeight: subtitle ? 68 : 56
    implicitWidth: 320
    radius: Theme.radiusSmall
    color: !interactive ? "transparent" : tap.pressed ? Theme.surfacePressed : hover.hovered ? Theme.surfaceHigh : "transparent"
    Behavior on color { ColorAnimation { duration: Theme.fast } }

    TwoLines {
        vertical: true
        anchors { left: parent.left; verticalCenter: parent.verticalCenter }
        height: parent.height - 24
        opacity: row.selected ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
    }

    RowLayout {
        anchors { fill: parent; leftMargin: 16; rightMargin: 12 }
        spacing: 14
        Icon {
            visible: row.iconPath !== ""
            path: row.iconPath
            size: 20
            color: row.iconTint
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Text {
                text: row.title
                color: Theme.text
                font.pixelSize: Theme.body
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Text {
                visible: row.subtitle !== ""
                text: row.subtitle
                color: Theme.textDim
                font.pixelSize: Theme.label
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }
        Row { id: trailingRow; spacing: Theme.gap; Layout.alignment: Qt.AlignVCenter }
    }
    Rectangle {
        visible: row.separator
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 16 }
        height: Theme.hairline
        color: Theme.stroke
    }
    HoverHandler { id: hover; enabled: row.interactive; cursorShape: Qt.PointingHandCursor }
    TapHandler {
        id: tap
        enabled: row.interactive
        onTapped: {
            Feedback.tap()
            row.tapped()
        }
    }
}
