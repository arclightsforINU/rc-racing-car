import QtQuick
import QtQuick.Layouts
import "../../components"
import ".."

StepPage {
    id: step
    title: txt["auth.ob.color.title"]
    subtitle: txt["auth.ob.color.body"]

    ProfileForm {
        id: form
        anchors { left: parent.left; right: parent.right; top: parent.top }
        showName: false
        showColor: true
        Component.onCompleted: { name = step.wizard.name; colorIndex = step.wizard.colorIndex }
        onColorIndexChanged: step.wizard.colorIndex = colorIndex
    }
}
