import QtQuick
import QtQuick.Layouts
import "../../components"
import ".."

StepPage {
    id: step
    title: txt["auth.ob.name.title"]
    subtitle: txt["auth.ob.name.body"]
    canNext: form.name.trim().length > 0

    ProfileForm {
        id: form
        anchors { left: parent.left; right: parent.right; top: parent.top }
        showName: true
        error: step.wizard.error
        Component.onCompleted: { name = step.wizard.name; colorIndex = step.wizard.colorIndex; Qt.callLater(focusName) }
        onNameChanged: { step.wizard.name = name; step.wizard.error = "" }
        onAccepted: if (step.canNext) step.activate()
    }
}
