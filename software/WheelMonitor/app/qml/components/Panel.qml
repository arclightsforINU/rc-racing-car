import QtQuick
import QtQuick.Layouts

// The one surface every screen builds on. Flat by default: a spaced label, a hairline, then the
// content on the window colour. `raised` is for floating things only (dialogs, sheets, drawers,
// menus, the alert card, toasts): a flat surface with a border and a soft shadow. Children go
// into a ColumnLayout (use Layout.fillWidth); `actions` sit at the right of the title row.
Item {
    id: panel
    property string title: ""
    property real padding: raised ? Theme.pad : 0
    property bool raised: false
    property color accentEdge: "transparent"   // a status colour along the left edge, if any
    default property alias content: body.data
    property alias actions: actionRow.data
    property alias spacing: body.spacing

    implicitWidth: Math.max(body.implicitWidth, header.implicitWidth) + 2 * padding
    implicitHeight: (header.visible ? header.implicitHeight + Theme.gap * 2 : 0) + body.implicitHeight + 2 * padding

    BorderImage {
        visible: panel.raised
        source: "../images/shadow.png"
        border { left: 64; top: 64; right: 64; bottom: 64 }
        anchors { fill: parent; leftMargin: -54; rightMargin: -54; topMargin: -48; bottomMargin: -62 }
        opacity: Theme.shadowOpacity
    }
    Rectangle {
        visible: panel.raised
        anchors.fill: parent
        radius: Theme.radius
        color: Theme.surface
        border.color: Theme.stroke
        border.width: Theme.hairline
    }
    Rectangle {
        visible: panel.accentEdge.a > 0
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; topMargin: Theme.radius; bottomMargin: Theme.radius }
        width: 2
        color: panel.accentEdge
    }

    ColumnLayout {
        id: header
        visible: panel.title !== ""
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: panel.padding }
        spacing: Theme.gap
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.gap
            Text {
                text: panel.title
                color: Theme.textFaint
                font.pixelSize: Theme.label
                font.weight: Theme.weightLabel
                font.letterSpacing: Theme.labelSpacing
                font.capitalization: Font.AllUppercase
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
            Row { id: actionRow; spacing: Theme.gap }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
    }

    ColumnLayout {
        id: body
        spacing: Theme.gap * 2
        anchors {
            left: parent.left; right: parent.right; margins: panel.padding
            top: header.visible ? header.bottom : parent.top
            topMargin: header.visible ? Theme.gap * 2 : panel.padding
        }
    }
}
