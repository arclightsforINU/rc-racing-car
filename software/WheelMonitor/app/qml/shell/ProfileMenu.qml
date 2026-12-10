import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// The signed-in user's card: who is signed in, the drive permission, and sign out.
Popup {
    id: menu
    readonly property var txt: backend.strings
    readonly property var user: backend.session.user
    readonly property bool canChange: backend.session.canChangeUser === true
    // The other profiles, as the lock screen lists them: every other user, and the guest unless this is one.
    readonly property var others: backend.session.users.filter(u => !user || u.id !== user.id)
                                  .concat(backend.session.guest === true ? [] : [{ guest: true }])
    function choose(entry) {
        menu.close()
        if (entry.guest) backend.signInGuest()
        else app.switchUser(entry.id)
    }
    width: 300
    padding: 0
    modal: false
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.fast } }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast } }
    background: Item {}

    contentItem: Panel {
        raised: true
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 16
            RowLayout {
                spacing: 14
                Avatar { size: 48; guest: backend.session.guest === true; name: menu.user ? menu.user.name : ""; colorIndex: menu.user ? menu.user.color : 0 }
                ColumnLayout {
                    spacing: 2
                    Text { text: menu.user ? menu.user.name : menu.txt["auth.guest"]; color: Theme.text; font.pixelSize: Theme.body; font.weight: Theme.weightLabel }
                    Text {
                        text: menu.user ? menu.txt["auth.role." + menu.user.role] : menu.txt["auth.guestHint"]
                        color: Theme.textDim; font.pixelSize: Theme.label
                    }
                }
            }
            Pill {
                text: backend.session.mayDrive ? menu.txt["auth.mayDrive"] : menu.txt["auth.viewOnly"]
                tone: backend.session.mayDrive ? Theme.green : Theme.amber
                iconPath: backend.session.mayDrive ? Icons.shieldCheck : Icons.lock
            }
            Caption {
                visible: menu.others.length > 0
                Layout.fillWidth: true
                text: menu.txt["auth.menu.switchTo"]
            }
            Repeater {
                model: menu.others
                delegate: Item {
                    id: choice
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredHeight: Theme.touch + Theme.gap
                    opacity: menu.canChange ? 1 : 0.38
                    HoverHandler { id: hover; enabled: menu.canChange; cursorShape: Qt.PointingHandCursor }
                    TapHandler { enabled: menu.canChange; onTapped: menu.choose(choice.modelData) }
                    Rectangle {
                        anchors.fill: parent
                        radius: Theme.radiusSmall
                        color: Theme.surfaceHigh
                        opacity: hover.hovered ? 0.6 : 0
                        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
                    }
                    RowLayout {
                        anchors { fill: parent; leftMargin: Theme.gap; rightMargin: Theme.gap }
                        spacing: 14
                        Avatar {
                            size: 36
                            guest: choice.modelData.guest === true
                            name: choice.modelData.guest ? "" : choice.modelData.name
                            colorIndex: choice.modelData.guest ? 0 : choice.modelData.color
                        }
                        ColumnLayout {
                            spacing: 2
                            Layout.fillWidth: true
                            Text {
                                Layout.fillWidth: true
                                text: choice.modelData.guest ? menu.txt["auth.guest"] : choice.modelData.name
                                color: Theme.text; font.pixelSize: Theme.body; elide: Text.ElideRight
                            }
                            Text {
                                Layout.fillWidth: true
                                text: choice.modelData.guest ? menu.txt["auth.guestHint"] : menu.txt["auth.role." + choice.modelData.role]
                                color: Theme.textFaint; font.pixelSize: Theme.label; elide: Text.ElideRight
                            }
                        }
                    }
                }
            }
            AppButton {
                Layout.fillWidth: true
                enabled: menu.canChange
                text: menu.txt["auth.signOut"]
                iconPath: Icons.logOut
                onClicked: { menu.close(); backend.signOut() }
            }
            Text {
                visible: !menu.canChange
                Layout.fillWidth: true
                text: menu.txt["auth.shiftToP"]
                color: Theme.amber
                font.pixelSize: Theme.label
                wrapMode: Text.WordWrap
            }
        }
    }
}
