import QtQuick
import QtQuick.Layouts
import "../components"

// One account in the user manager: who, role, whether a face is enrolled. Tapping the row opens
// what can be done with it.
Item {
    id: row
    readonly property var txt: backend.strings
    property var user
    property bool isSelf: false
    property bool expanded: false
    property bool faceAvailable: false
    property string faceReason: ""
    readonly property int headHeight: 72
    readonly property var roles: ["driver", "admin"]

    signal toggled()
    signal roleChosen(string role)
    signal renameRequested()
    signal pinRequested()
    signal faceRequested()
    signal removeRequested()

    implicitHeight: headHeight + detail.height + Theme.hairline

    Rectangle {
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: rule.top }
        radius: Theme.radiusSmall
        color: Theme.surfaceHigh
        opacity: hover.hovered && !row.expanded ? 0.6 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }
    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: { Feedback.select(); row.toggled() } }

    TwoLines {
        vertical: true
        height: row.headHeight - 2 * Theme.gap * 2
        y: Theme.gap * 2
        opacity: row.expanded ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
    }

    RowLayout {
        id: head
        anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: Theme.pad; rightMargin: Theme.gap }
        height: row.headHeight
        spacing: Theme.gap * 2
        Avatar { size: 40; name: row.user.name; colorIndex: row.user.color }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Text {
                text: row.isSelf ? row.user.name + "  ·  " + row.txt["auth.um.you"] : row.user.name
                color: Theme.text
                font.pixelSize: Theme.body
                font.weight: Font.Medium
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Text {
                text: row.txt["auth.role." + row.user.role]
                color: Theme.textDim
                font.pixelSize: Theme.label
            }
        }
        Row {
            visible: row.user.hasFace
            spacing: Theme.gap
            Layout.alignment: Qt.AlignVCenter
            Rectangle { width: 6; height: 6; radius: 3; color: Theme.green; anchors.verticalCenter: parent.verticalCenter }
            Text { text: row.txt["auth.um.faceBadge"]; color: Theme.textDim; font.pixelSize: Theme.label }
        }
        Icon {
            path: Icons.chevronDown
            size: 20
            strokeWidth: 1.5
            color: Theme.textFaint
            rotation: row.expanded ? 180 : 0
            Behavior on rotation { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
        }
    }

    Item {
        id: detail
        anchors { left: parent.left; right: parent.right; top: head.bottom; leftMargin: Theme.pad }
        height: row.expanded ? actions.implicitHeight + Theme.gap * 2 : 0
        clip: true
        Behavior on height { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }

        ColumnLayout {
            id: actions
            width: parent.width
            spacing: 0
            RowLayout {
                Layout.fillWidth: true
                Layout.preferredHeight: Theme.touch
                Text {
                    Layout.fillWidth: true
                    Layout.leftMargin: Theme.gap
                    text: row.txt["auth.um.role"]
                    color: Theme.textDim
                    font.pixelSize: Theme.body
                }
                Segmented {
                    options: row.roles.map(r => ({ value: r, label: row.txt["auth.role." + r] }))
                    value: row.user.role
                    onActivated: (value) => row.roleChosen(value)
                }
            }
            ActionRow { Layout.fillWidth: true; text: row.txt["auth.um.rename"]; onClicked: row.renameRequested() }
            ActionRow { Layout.fillWidth: true; text: row.txt["auth.um.resetPin"]; onClicked: row.pinRequested() }
            ActionRow {
                Layout.fillWidth: true
                text: row.user.hasFace ? row.txt["auth.um.faceRe"] : row.txt["auth.um.faceEnroll"]
                enabled: row.faceAvailable
                onClicked: row.faceRequested()
            }
            Text {
                Layout.fillWidth: true
                Layout.leftMargin: Theme.gap
                visible: !row.faceAvailable
                text: row.txt["auth.um.faceUnavailable"] + (row.faceReason !== "" ? " \u00B7 " + row.faceReason : "")
                color: Theme.textFaint
                font.pixelSize: Theme.label
                wrapMode: Text.WordWrap
            }
            ActionRow { Layout.fillWidth: true; visible: !row.isSelf; danger: true; text: row.txt["auth.um.remove"]; onClicked: row.removeRequested() }
        }
    }

    Rectangle {
        id: rule
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: Theme.hairline
        color: Theme.stroke
    }
}
