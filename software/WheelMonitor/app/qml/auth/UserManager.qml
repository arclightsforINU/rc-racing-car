import QtQuick
import QtQuick.Layouts
import "../components"

// Accounts for admins: add, rename, change role, reset PIN, enrol a face, remove one or all. Every
// change comes back from the backend as {ok, error}; an error is shown as a toast. Settings places
// this panel in its column with Layout.fillWidth.
Panel {
    id: manager
    readonly property var txt: backend.strings
    readonly property var session: backend.session
    property string openId: ""                         // the user whose actions are open

    title: txt["auth.um.title"]
    spacing: 0

    function answer(result, message) {
        if (result.ok) app.toast("info", message)
        else app.toast("error", result.error)
    }

    function confirmRemove(user) {
        app.confirm({
            title: txt["auth.um.removeTitle"].replace("%1", user.name),
            body: txt["auth.um.removeBody"],
            confirmText: txt["auth.um.remove"],
            danger: true,
            onConfirm: () => manager.answer(backend.removeUser(user.id), txt["auth.um.removed"])
        })
    }

    // Removing everyone ends the session, which unloads this panel before the answer comes back, so the
    // answer is handled without it; on success the first-run screens take over.
    function confirmRemoveAll() {
        app.confirm({
            title: txt["auth.um.removeAllTitle"],
            body: txt["auth.um.removeAllBody"],
            confirmText: txt["auth.um.removeAllConfirm"],
            danger: true,
            onConfirm: () => {
                const result = backend.removeAllUsers()
                if (!result.ok) app.toast("error", result.error)
            }
        })
    }

    actions: [
        AppButton {
            text: manager.txt["auth.um.add"]
            kind: "primary"
            compact: true
            onClicked: sheet.show("add", null)
        }
    ]

    Text {
        Layout.fillWidth: true
        visible: manager.session.problems.length > 0
        text: manager.txt["auth.um.problems"].replace("%1", manager.session.problems.join("; "))
        color: Theme.amber
        font.pixelSize: Theme.label
        wrapMode: Text.WordWrap
    }
    Repeater {
        model: manager.session.users
        delegate: UserRow {
            required property var modelData
            Layout.fillWidth: true
            user: modelData
            isSelf: manager.session.user ? manager.session.user.id === modelData.id : false
            expanded: manager.openId === modelData.id
            faceAvailable: backend.face.available === true
            faceReason: manager.txt[backend.face.reasonKey || ""] || ""
            onToggled: manager.openId = expanded ? "" : modelData.id
            onRoleChosen: (role) => manager.answer(backend.setRole(modelData.id, role), manager.txt["auth.um.roleSet"])
            onRenameRequested: sheet.show("rename", modelData)
            onPinRequested: sheet.show("pin", modelData)
            onFaceRequested: faceSheet.show(modelData)
            onRemoveRequested: manager.confirmRemove(modelData)
        }
    }

    ActionRow {
        Layout.fillWidth: true
        Layout.topMargin: Theme.gap
        danger: true
        enabled: manager.session.canChangeUser === true
        text: manager.txt["auth.um.removeAll"]
        onClicked: manager.confirmRemoveAll()
    }

    UserSheet { id: sheet }
    FaceSheet { id: faceSheet }
}
