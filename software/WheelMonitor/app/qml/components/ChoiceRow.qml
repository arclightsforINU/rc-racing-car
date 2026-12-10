import QtQuick
import QtQuick.Layouts

// A row of a list where one entry is selected: the selected one is set in the full text colour and
// carries the two-lines mark; `trailing` holds an optional status at the right.
Item {
    id: row
    property string title
    property string subtitle: ""
    property bool selected: false
    property bool divider: true
    // The mark hangs in the margin to the left, so the text lines up with the rows around the list.
    property bool hanging: false
    property alias trailing: trailingRow.data
    signal tapped()

    Layout.fillWidth: true
    implicitHeight: subtitle !== "" ? Theme.touch + Theme.gap * 2 : Theme.touch + Theme.gap

    Rectangle {
        anchors.fill: parent
        color: Theme.surfaceHigh
        opacity: press.pressed ? 1 : hover.hovered ? 0.6 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }
    TwoLines {
        vertical: true
        x: row.hanging ? -Theme.pad : 0
        height: Theme.gap * 3
        anchors.verticalCenter: parent.verticalCenter
        opacity: row.selected ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
    }
    RowLayout {
        anchors { fill: parent; leftMargin: row.hanging ? 0 : Theme.pad }
        spacing: Theme.gap * 2
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Text {
                text: row.title
                color: row.selected || hover.hovered ? Theme.text : Theme.textDim
                font.pixelSize: Theme.body
                Layout.fillWidth: true
                elide: Text.ElideRight
                Behavior on color { ColorAnimation { duration: Theme.fast } }
            }
            Text {
                visible: row.subtitle !== ""
                text: row.subtitle
                color: Theme.textFaint
                font.pixelSize: Theme.label
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
        }
        Row { id: trailingRow; spacing: Theme.gap; Layout.alignment: Qt.AlignVCenter }
    }
    Rectangle {
        visible: row.divider
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: Theme.hairline
        color: Theme.stroke
    }
    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler {
        id: press
        onTapped: {
            Feedback.select()
            row.tapped()
        }
    }
}
