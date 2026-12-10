import QtQuick
import QtQuick.Layouts
import "../components"
import "circuit/format.js" as Format

// The way into the circuit check from the Diagnostics page, and a line about the last one.
Panel {
    readonly property var txt: backend.strings
    readonly property var cc: backend.circuit
    readonly property bool hasLast: cc.phase === "idle" && cc.results !== undefined && cc.results.length > 0

    title: txt["circuit.entry.title"]

    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.gap * 3
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Text {
                Layout.fillWidth: true
                text: cc.blocker !== "" ? txt["circuit.blocker." + cc.blocker] : txt["circuit.entry.body"]
                color: cc.blocker !== "" ? Theme.amber : Theme.textDim
                font.pixelSize: Theme.body
                wrapMode: Text.WordWrap
            }
            Text {
                visible: hasLast
                text: hasLast ? txt["circuit.entry.last"] + ": " + Format.fill(txt["circuit.entry.summary"],
                    [cc.counts.pass, cc.counts.fail + cc.counts.refused, cc.counts.skipped + cc.counts.unanswered]) : ""
                color: Theme.textFaint
                font.pixelSize: Theme.label + 1
            }
        }
        AppButton {
            visible: hasLast
            kind: "ghost"
            text: txt["circuit.entry.open"]
            onClicked: backend.circuitReview()
        }
        AppButton {
            kind: "secondary"
            text: txt["circuit.entry.start"]
            onClicked: backend.circuitOpen()
        }
    }
}
