import QtQuick
import QtQuick.Layouts
import "../../components"
import ".."

// Optional face enrolment. Runs after the profile exists: the face engine needs a user id.
StepPage {
    id: step
    title: txt["auth.ob.face.title"]
    subtitle: txt["auth.ob.face.body"]
    readonly property bool available: backend.face.available === true
    property bool scanning: false
    readonly property bool enrolled: scanning && backend.face.done === true
    readonly property int scanReserve: 130               // height the prompt, pips and buttons take under the ring
    readonly property real scanMax: 300

    showSubtitle: !scanning
    canBack: false
    hasNext: !scanning || enrolled
    skippable: available && !scanning
    nextText: !available || enrolled ? txt["auth.ob.face.continue"] : txt["auth.ob.face.start"]

    function activate() {
        if (!available || enrolled) {
            wizard.advance()
            return
        }
        scanning = true
        backend.startFaceEnroll(wizard.userId)
    }

    Component.onDestruction: if (scanning && !enrolled) backend.stopFace()

    ColumnLayout {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        spacing: Theme.pad
        visible: !step.scanning

        IconRing {
            iconPath: step.available ? Icons.faceId : Icons.cameraOff
            tone: step.available ? Theme.accent : Theme.textFaint
        }
        Text {
            Layout.fillWidth: true
            visible: !step.available
            text: step.txt["auth.ob.face.unavailable"]
            color: Theme.text
            font.pixelSize: Theme.heading
            font.weight: Font.Light
        }
        Text {
            Layout.fillWidth: true
            visible: !step.available
            text: step.txt["auth.ob.face.unavailableBody"]
            color: Theme.textDim
            font.pixelSize: Theme.body
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true
            visible: !step.available && (backend.face.reasonKey || "") !== ""
            text: step.txt[backend.face.reasonKey || ""] || ""
            color: Theme.textFaint
            font.pixelSize: Theme.label
            wrapMode: Text.WordWrap
        }
    }

    FaceScan {
        anchors.horizontalCenter: parent.horizontalCenter
        visible: step.scanning
        mode: "enroll"
        diameter: Math.min(step.scanMax, parent.height - step.scanReserve)
        onCancelled: step.scanning = false
        onRetryRequested: backend.startFaceEnroll(step.wizard.userId)
    }
}
