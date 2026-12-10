import QtQuick
import QtQuick.Layouts
import "../../components"
import "format.js" as Format

// One table: every step with its outcome and what to fix. A row that failed opens its details; any
// row can be tested again.
ScrollPage {
    id: view

    readonly property var txt: backend.strings
    readonly property var cc: backend.circuit
    signal inspect(var row)

    maxContentWidth: 960
    gutter: Theme.margin
    spacing: Theme.gap * 3

    Text {
        text: txt["circuit.results.title"]
        color: Theme.text
        font.pixelSize: Theme.title
        font.weight: Font.Light
    }
    Text {
        text: Format.fill(txt["circuit.entry.summary"], [cc.counts.pass, cc.counts.fail + cc.counts.refused,
                                                         cc.counts.skipped + cc.counts.unanswered])
        color: Theme.textDim
        font.pixelSize: Theme.body
    }
    ColumnLayout {
        Layout.fillWidth: true
        spacing: 0
        Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
        Repeater {
            model: cc.results
            delegate: Item {
                id: line
                required property var modelData
                readonly property bool opens: modelData.outcome === "fail" || modelData.outcome === "refused"
                Layout.fillWidth: true
                implicitHeight: Math.max(Theme.touch + Theme.gap, fix.implicitHeight + Theme.gap * 3)

                Rectangle {
                    anchors.fill: parent
                    color: tap.pressed ? Theme.surfacePressed : hover.hovered && line.opens ? Theme.surfaceHigh : "transparent"
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                RowLayout {
                    anchors.fill: parent
                    spacing: Theme.gap * 3
                    StatusDot { tone: Format.tones[line.modelData.outcome]; Layout.alignment: Qt.AlignTop; Layout.topMargin: Theme.gap * 2 + 3 }
                    Text {
                        text: txt["circuit.step." + line.modelData.step]
                        color: Theme.text
                        font.pixelSize: Theme.body
                        Layout.preferredWidth: 200
                        Layout.alignment: Qt.AlignTop
                        Layout.topMargin: Theme.gap * 1.5
                    }
                    Text {
                        text: txt["circuit.outcome." + line.modelData.outcome]
                        color: Tone.loud(Format.tones[line.modelData.outcome]) ? Tone.color(Format.tones[line.modelData.outcome]) : Theme.textDim
                        font.pixelSize: Theme.body
                        Layout.preferredWidth: 130
                        Layout.alignment: Qt.AlignTop
                        Layout.topMargin: Theme.gap * 1.5
                    }
                    Text {
                        id: fix
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignTop
                        Layout.topMargin: Theme.gap * 1.5
                        text: line.modelData.reason !== "" ? txt["circuit.fix." + line.modelData.reason] : ""
                        color: Theme.textDim
                        font.pixelSize: Theme.label + 1
                        wrapMode: Text.WordWrap
                    }
                    AppButton {
                        compact: true
                        kind: "ghost"
                        text: txt["circuit.action.rerun"]
                        enabled: cc.blocker === ""
                        Layout.alignment: Qt.AlignVCenter
                        onClicked: backend.circuitRerun(line.modelData.step)
                    }
                }
                HoverHandler { id: hover; cursorShape: line.opens ? Qt.PointingHandCursor : Qt.ArrowCursor }
                TapHandler {
                    id: tap
                    enabled: line.opens
                    onTapped: { Feedback.open(); view.inspect(line.modelData) }
                }
                Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: Theme.hairline; color: Theme.stroke }
            }
        }
    }
    AppButton {
        kind: "primary"
        text: txt["circuit.action.done"]
        onClicked: backend.circuitLeave()
    }
}
