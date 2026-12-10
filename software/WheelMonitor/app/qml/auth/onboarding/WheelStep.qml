import QtQuick
import QtQuick.Layouts
import "../../components"

StepPage {
    id: step
    title: txt["auth.ob.wheel.title"]
    subtitle: txt["auth.ob.wheel.body"]
    readonly property var wheel: backend.wheel

    ColumnLayout {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        spacing: Theme.margin

        RowLayout {
            spacing: Theme.gap
            Rectangle {
                width: 6; height: 6; radius: 3
                color: step.wheel.present ? Theme.green : Theme.amber
            }
            Text {
                text: step.wheel.present ? step.wheel.name : step.txt["auth.ob.wheel.none"]
                color: Theme.textDim
                font.pixelSize: Theme.body
            }
        }
        Text {
            Layout.fillWidth: true
            visible: !step.wheel.present
            text: step.wheel.problem ? step.wheel.problem : step.txt["auth.ob.wheel.noneBody"]
            color: Theme.textFaint
            font.pixelSize: Theme.label
            wrapMode: Text.WordWrap
            Layout.topMargin: -Theme.gap * 2
        }
        WheelBar {
            Layout.fillWidth: true
            label: step.txt["auth.ob.wheel.steering"]
            centered: true
            value: step.wheel.present ? step.wheel.steeringPct : null
        }
        WheelBar {
            Layout.fillWidth: true
            label: step.txt["auth.ob.wheel.brake"]
            value: step.wheel.present ? step.wheel.brakePct : null
        }
        WheelBar {
            Layout.fillWidth: true
            label: step.txt["auth.ob.wheel.accel"]
            value: step.wheel.present ? step.wheel.accelPct : null
        }
        AppButton {
            text: step.txt["auth.ob.wheel.map"]
            kind: "ghost"
            compact: true
            onClicked: map.open()
        }
    }
    WheelMapSheet { id: map }
}
