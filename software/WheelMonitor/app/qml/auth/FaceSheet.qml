import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// A modal face enrolment for one user, started by an admin from the user manager.
Popup {
    id: sheet
    readonly property var txt: backend.strings
    property var user: null
    readonly property bool done: backend.face.done === true
    readonly property int closeDelayMs: 1200           // how long the success stays on screen

    function show(target) {
        user = target
        open()
        backend.startFaceEnroll(target.id)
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

    onClosed: if (!done) backend.stopFace()
    onOpened: Feedback.open()
    onDoneChanged: if (done && opened) closeTimer.restart()

    Timer {
        id: closeTimer
        interval: sheet.closeDelayMs
        onTriggered: { app.toast("info", sheet.txt["auth.um.faceSaved"]); sheet.close() }
    }

    contentItem: Panel {
        raised: true
        implicitHeight: col.implicitHeight + 2 * padding
        ColumnLayout {
            id: col
            Layout.fillWidth: true
            spacing: Theme.pad
            Text {
                text: sheet.txt["auth.um.sheet.face"].replace("%1", sheet.user ? sheet.user.name : "")
                color: Theme.text
                font.pixelSize: Theme.heading
                font.weight: Font.DemiBold
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
            FaceScan {
                Layout.alignment: Qt.AlignHCenter
                mode: "enroll"
                diameter: 300
                maskColor: Theme.surface
                onCancelled: sheet.close()
                onRetryRequested: backend.startFaceEnroll(sheet.user.id)
            }
        }
    }
}
