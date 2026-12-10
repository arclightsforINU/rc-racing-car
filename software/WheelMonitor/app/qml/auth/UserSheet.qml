import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// A modal form for one account change: add a user (name and colour, role, PIN), rename one, or set
// a new PIN. One question per page. open with show(mode, user): mode is "add", "rename" or "pin";
// user is the account for rename and pin.
Popup {
    id: sheet
    readonly property var txt: backend.strings
    property string mode: "add"
    property string page: "identity"                   // "identity" | "role" | "pin"
    property var user: null
    readonly property bool adding: mode === "add"
    readonly property string titleText: adding ? txt["auth.um.sheet.add"]
                                        : mode === "rename" ? txt["auth.um.sheet.rename"]
                                        : txt["auth.um.sheet.pin"].replace("%1", user ? user.name : "")
    readonly property var nextPage: ({ identity: "role", role: "pin" })
    readonly property var previousPage: ({ role: "identity", pin: "role" })

    function show(newMode, target) {
        mode = newMode
        user = target
        page = newMode === "pin" ? "pin" : "identity"
        form.error = ""
        form.name = newMode === "rename" ? target.name : ""
        form.colorIndex = target ? target.color : 0
        form.role = "driver"
        setup.restart()
        open()
        if (page === "identity") form.focusName()
    }

    function report(result, message) {
        if (result.ok) {
            app.toast("info", message)
            close()
            return
        }
        if (mode === "pin") {
            app.toast("error", result.error)
            close()
            return
        }
        form.error = result.error
        page = "identity"
    }

    function next() {
        if (form.name.trim() === "") return
        if (adding) page = nextPage[page]
        else report(backend.renameUser(user.id, form.name.trim()), txt["auth.um.renamed"])
    }

    function back() {
        page = previousPage[page]
        setup.restart()
    }

    function finishPin(pin) {
        if (adding) report(backend.addUser(form.name.trim(), form.role, form.colorIndex, pin), txt["auth.um.added"].replace("%1", form.name.trim()))
        else report(backend.setPin(user.id, pin), txt["auth.um.pinSet"])
    }

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 480
    modal: true
    focus: true
    padding: 0
    closePolicy: Popup.CloseOnEscape
    Overlay.modal: Rectangle { color: Theme.scrim }
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.normal }
    }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast } }
    background: Item {}
    onOpened: Feedback.open()
    onClosed: Feedback.close()

    contentItem: Panel {
        raised: true
        implicitHeight: col.implicitHeight + 2 * padding
        ColumnLayout {
            id: col
            Layout.fillWidth: true
            spacing: Theme.pad

            Text {
                text: sheet.titleText
                color: Theme.text
                font.pixelSize: Theme.heading
                font.weight: Font.DemiBold
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
            ProfileForm {
                id: form
                Layout.fillWidth: true
                visible: sheet.page !== "pin"
                showName: sheet.page === "identity"
                showColor: sheet.page === "identity" && sheet.adding
                showRole: sheet.page === "role"
                onAccepted: sheet.next()
            }
            PinSetup {
                id: setup
                Layout.alignment: Qt.AlignHCenter
                visible: sheet.page === "pin"
                keySize: 52
                onCompleted: (pin) => sheet.finishPin(pin)
            }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                spacing: Theme.gap
                AppButton {
                    visible: sheet.adding && sheet.page !== "identity"
                    text: sheet.txt["auth.ob.back"]
                    kind: "ghost"
                    onClicked: sheet.back()
                }
                AppButton { text: sheet.txt["action.cancel"]; kind: "ghost"; onClicked: sheet.close() }
                AppButton {
                    visible: sheet.page !== "pin"
                    enabled: form.name.trim() !== ""
                    kind: "primary"
                    text: sheet.adding ? sheet.txt["auth.ob.next"] : sheet.txt["auth.um.sheet.save"]
                    onClicked: sheet.next()
                }
            }
        }
    }
}
