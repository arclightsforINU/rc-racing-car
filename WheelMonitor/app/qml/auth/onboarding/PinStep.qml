import QtQuick
import QtQuick.Layouts
import "../../components"
import ".."

StepPage {
    id: step
    title: setup.confirming ? txt["auth.pin.confirm"] : txt["auth.pin.create"]
    subtitle: txt["auth.ob.pin.body"]
    hasNext: false
    readonly property int padOverhead: 150              // dots, status and hint around the keys
    readonly property int keyMin: 48
    readonly property int keyMax: 64

    PinSetup {
        id: setup
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top }
        showHeading: false
        keySize: Math.max(step.keyMin, Math.min(step.keyMax, (parent.height - step.padOverhead) / 4))
        onCompleted: (pin) => { step.wizard.pin = pin; step.wizard.commit() }
    }
}
