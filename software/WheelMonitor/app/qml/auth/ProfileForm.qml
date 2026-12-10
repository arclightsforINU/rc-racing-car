import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// Who a profile is, one question per part: name, avatar colour, role. The owner shows the parts
// it asks for; the monogram above them follows the answers.
ColumnLayout {
    id: form
    readonly property var txt: backend.strings
    property alias name: nameField.text
    property int colorIndex: 0
    property string role: "driver"
    property bool showName: true
    property bool showColor: false
    property bool showRole: false
    property string error: ""
    readonly property int nameMax: 24                  // carlink.users.NAME_MAX
    readonly property int monogramSize: 72
    readonly property int swatchSize: 24
    readonly property var roles: ["driver", "admin"]
    signal accepted()

    spacing: 32

    function focusName() { nameField.focusInput() }

    Avatar {
        visible: form.showName || form.showColor
        size: form.monogramSize
        name: nameField.text.trim()
        colorIndex: form.colorIndex
    }

    ColumnLayout {
        visible: form.showName
        Layout.fillWidth: true
        spacing: Theme.gap
        AuthField {
            id: nameField
            Layout.fillWidth: true
            label: form.txt["auth.form.name"]
            placeholder: form.txt["auth.form.namePlaceholder"]
            maxLength: form.nameMax
            onAccepted: form.accepted()
        }
        Text {
            Layout.fillWidth: true
            Layout.preferredHeight: Theme.label * 1.5
            text: form.error
            color: Theme.red
            font.pixelSize: Theme.label
            elide: Text.ElideRight
        }
    }

    Row {
        visible: form.showColor
        spacing: Theme.gap
        Repeater {
            model: Theme.avatarColors.length
            delegate: AbstractButton {
                id: swatch
                required property int index
                width: Theme.touch; height: Theme.touch
                focusPolicy: Qt.StrongFocus
                onClicked: { Feedback.select(); form.colorIndex = index }
                background: Rectangle {
                    radius: width / 2
                    color: swatch.hovered ? Theme.surfaceHigh : "transparent"
                }
                contentItem: Item {
                    Rectangle {
                        anchors.centerIn: parent
                        width: form.swatchSize; height: width; radius: width / 2
                        color: Theme.avatarColors[swatch.index]
                    }
                    Rectangle {
                        anchors.centerIn: parent
                        width: form.swatchSize + 2 * Theme.gap; height: width; radius: width / 2
                        color: "transparent"
                        border.color: Theme.accent
                        border.width: Theme.hairline
                        opacity: form.colorIndex === swatch.index ? 1 : 0
                        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
                    }
                }
            }
        }
    }

    ColumnLayout {
        visible: form.showRole
        Layout.fillWidth: true
        spacing: Theme.gap * 2
        Segmented {
            options: form.roles.map(r => ({ value: r, label: form.txt["auth.role." + r] }))
            value: form.role
            onActivated: (value) => form.role = value
        }
        Text {
            text: form.role === "admin" ? form.txt["auth.form.roleAdmin"] : form.txt["auth.form.roleDriver"]
            color: Theme.textDim
            font.pixelSize: Theme.label
        }
    }
}
