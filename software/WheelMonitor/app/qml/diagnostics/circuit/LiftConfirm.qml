import QtQuick
import QtQuick.Layouts
import "../../components"

// The ESC step runs the motor: the person must say the wheels are off the ground first.
Item {
    readonly property var txt: backend.strings

    EmptyState {
        anchors.fill: parent
        title: txt["circuit.lift.title"]
        body: txt["circuit.lift.body"]
        AppButton {
            Layout.preferredWidth: 360
            kind: "primary"
            text: txt["circuit.lift.ok"]
            onClicked: backend.circuitConfirm()
        }
        AppButton {
            Layout.preferredWidth: 360
            kind: "ghost"
            text: txt["circuit.action.skip"]
            onClicked: backend.circuitSkip()
        }
    }
}
