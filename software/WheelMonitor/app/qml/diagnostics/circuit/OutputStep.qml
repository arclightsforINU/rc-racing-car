import QtQuick
import QtQuick.Layouts
import "../../components"
import "format.js" as Format

// One output (lamp, buzzer, servo, motor, LCD): the car's acknowledgement first, so that a "no"
// means the part or its wiring and not the link or this program, then the question.
Item {
    readonly property var txt: backend.strings
    readonly property var cc: backend.circuit
    readonly property bool asking: cc.phase === "ask"
    readonly property string stepName: txt["circuit.step." + cc.step]
        + (cc.stageCount > 1 ? " " + Format.fill(txt["circuit.stage"], [cc.stageNumber, cc.stageCount]) : "")
    readonly property string title: asking ? txt["circuit.q." + cc.stage]
        : cc.phase === "run" ? (cc.arming ? txt["circuit.arming"] : txt["circuit.running"]) : txt["circuit.waiting"]
    // The car's own words, as it printed them.
    readonly property string ack: cc.ackLevel === null ? "" : txt["circuit.ack"]

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(480, parent.width)
        spacing: Theme.gap * 2

        Caption { text: stepName; Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter }
        Text {
            Layout.fillWidth: true
            text: title
            color: Theme.text
            font.pixelSize: Theme.title
            font.weight: Font.Light
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }
        Text {
            visible: text !== ""
            Layout.fillWidth: true
            text: ack
            color: Theme.textDim
            font.pixelSize: Theme.label + 1
            horizontalAlignment: Text.AlignHCenter
        }
        ColumnLayout {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: Theme.gap * 2
            spacing: Theme.gap * 2
            Repeater {
                model: asking ? cc.answers : []
                delegate: AppButton {
                    required property string modelData
                    Layout.preferredWidth: 360
                    kind: modelData === "yes" ? "primary" : "secondary"
                    text: txt["circuit.answer." + modelData]
                    onClicked: backend.circuitAnswer(modelData)
                }
            }
            AppButton {
                visible: asking && cc.repeatable
                Layout.preferredWidth: 360
                kind: "ghost"
                text: txt["circuit.action.repeat"]
                onClicked: backend.circuitRepeat()
            }
            AppButton {
                Layout.preferredWidth: 360
                kind: "ghost"
                text: txt["circuit.action.skip"]
                onClicked: backend.circuitSkip()
            }
        }
    }
}
