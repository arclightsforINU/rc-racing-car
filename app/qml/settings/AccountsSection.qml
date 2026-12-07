import QtQuick
import QtQuick.Layouts
import "../components"

ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property var session: backend.session
    readonly property var user: session.user
    readonly property bool guest: !user
    spacing: Theme.gap * 5

    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.pad
        Avatar {
            size: 48
            guest: section.guest
            name: section.user ? section.user.name : ""
            colorIndex: section.user ? section.user.color : 0
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Text {
                text: section.user ? section.user.name : section.txt["auth.guest"]
                color: Theme.text
                font.pixelSize: Theme.heading
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Text {
                text: (section.guest ? "" : section.txt["auth.role." + section.user.role] + "   ")
                      + section.txt[section.session.mayDrive ? "auth.mayDrive" : "auth.viewOnly"]
                color: Theme.textDim
                font.pixelSize: Theme.label
            }
        }
        ColumnLayout {
            spacing: 4
            AppButton {
                Layout.alignment: Qt.AlignRight
                enabled: section.session.canChangeUser === true
                text: section.txt["auth.signOut"]
                iconPath: Icons.logOut
                onClicked: backend.signOut()
            }
            Text {
                visible: section.session.canChangeUser !== true
                text: section.txt["auth.shiftToP"]
                color: Theme.amber
                font.pixelSize: Theme.label
            }
        }
    }

    // Built by the accounts screens; until that file exists the Loader stays empty.
    Loader {
        Layout.fillWidth: true
        active: section.session.admin === true
        visible: status === Loader.Ready
        source: "../auth/UserManager.qml"
    }
}
