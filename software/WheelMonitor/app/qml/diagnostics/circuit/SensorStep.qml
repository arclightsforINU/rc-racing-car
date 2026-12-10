import QtQuick
import QtQuick.Layouts
import "../../components"
import "format.js" as Format

// A sensor judged from the car's readings: the live value on a bar with the numbers it must reach.
Item {
    readonly property var txt: backend.strings
    readonly property var cc: backend.circuit
    readonly property var sense: cc.sense
    readonly property bool hasValue: sense && sense.value !== null && sense.value !== undefined
    readonly property real fullScale: sense ? sense.max : 1

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(560, parent.width)
        spacing: Theme.gap * 2

        Caption { text: txt["circuit.step." + cc.step]; Layout.fillWidth: true }
        Text {
            Layout.fillWidth: true
            text: sense ? Format.fill(txt[sense.prompt], sense.args) : ""
            color: Theme.text
            font.pixelSize: Theme.heading
            font.weight: Font.Light
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.topMargin: Theme.gap * 2
            text: hasValue ? sense.value : Fmt.none
            color: hasValue ? Theme.text : Theme.textFaint
            font.pixelSize: Theme.display
            font.weight: Theme.weightDisplay
            font.features: { "tnum": 1 }
        }
        Item {
            Layout.fillWidth: true
            implicitHeight: 28
            LevelBar {
                id: bar
                width: parent.width
                anchors.verticalCenter: parent.verticalCenter
                fraction: hasValue ? sense.value / fullScale : 0
                tone: cc.passed ? Theme.green : Theme.accent
            }
            Repeater {
                model: sense ? sense.marks : []
                delegate: Rectangle {
                    required property real modelData
                    x: Math.max(0, Math.min(1, modelData / fullScale)) * bar.width
                    anchors.verticalCenter: parent.verticalCenter
                    width: Theme.hairline
                    height: 14
                    color: Theme.textDim
                }
            }
        }
        Repeater {
            model: sense ? sense.goals : []
            delegate: RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: Theme.gap * 1.5
                StatusDot { tone: modelData.reached ? "ok" : "idle" }
                Text {
                    text: Format.fill(txt[modelData.key], modelData.args)
                    color: modelData.reached ? Theme.text : Theme.textDim
                    font.pixelSize: Theme.body
                }
            }
        }
        StatusText {
            visible: cc.passed
            text: txt["circuit.sense.passed"]
            tone: Theme.green
            size: Theme.body
        }
        Text {
            visible: !cc.passed
            text: Format.fill(txt["circuit.sense.remaining"], [Math.ceil(cc.remainingS)])
            color: Theme.textFaint
            font.pixelSize: Theme.label
            font.features: { "tnum": 1 }
        }
        RowLayout {
            Layout.topMargin: Theme.gap * 2
            spacing: Theme.gap * 2
            AppButton {
                visible: !cc.passed
                kind: "secondary"
                text: txt["circuit.action.judge"]
                onClicked: backend.circuitJudge()
            }
            AppButton {
                kind: "ghost"
                text: txt["circuit.action.skip"]
                onClicked: backend.circuitSkip()
            }
        }
    }
}
