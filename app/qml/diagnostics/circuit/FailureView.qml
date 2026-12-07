import QtQuick
import QtQuick.Layouts
import "../../components"
import "format.js" as Format

// What the check found for one step: the outcome, what to fix, and (when a part failed) which pin,
// wire and part to check, from the design page. `live` is the step that has just ended, with the
// choice to test it again or go on; otherwise a result opened from the results page.
ScrollPage {
    id: view

    property var row
    property bool live: true
    readonly property var txt: backend.strings
    readonly property bool judged: row !== null && row !== undefined && row.outcome === "fail"
    property string openAlso: ""
    signal closed()

    maxContentWidth: 960
    gutter: Theme.margin
    spacing: Theme.gap * 4

    Component.onCompleted: contentY = -topMargin
    onRowChanged: contentY = -topMargin

    ColumnLayout {
        Layout.fillWidth: true
        spacing: Theme.gap * 1.5
        Text {
            text: row ? txt["circuit.step." + row.step] : ""
            color: Theme.text
            font.pixelSize: Theme.title
            font.weight: Font.Light
        }
        StatusText {
            text: row ? txt["circuit.outcome." + row.outcome] : ""
            tone: Tone.color(row ? Format.tones[row.outcome] : "idle")
            size: Theme.body
        }
        Text {
            Layout.fillWidth: true
            Layout.topMargin: Theme.gap
            visible: !!row && row.reason !== ""
            text: row && row.reason !== "" ? txt["circuit.fix." + row.reason] : ""
            color: Theme.text
            font.pixelSize: Theme.heading
            font.weight: Font.Light
            wrapMode: Text.WordWrap
        }
        Text {
            visible: !!row && row.detail !== ""
            text: row ? row.detail : ""
            color: Theme.textFaint
            font.family: Theme.mono
            font.pixelSize: Theme.label
        }
        RowLayout {
            Layout.topMargin: Theme.gap * 2
            spacing: Theme.gap * 2
            AppButton {
                kind: "primary"
                text: view.live ? txt["circuit.action.retry"] : txt["circuit.action.rerun"]
                enabled: backend.circuit.blocker === ""
                onClicked: {
                    if (view.live) backend.circuitRetry()
                    else { backend.circuitRerun(view.row.step); view.closed() }
                }
            }
            AppButton {
                kind: "secondary"
                text: view.live ? txt["circuit.action.next"] : txt["circuit.action.back"]
                onClicked: view.live ? backend.circuitNext() : view.closed()
            }
        }
        Text {
            visible: view.live && backend.circuit.blocker !== ""
            text: backend.circuit.blocker !== "" ? txt["circuit.blocker." + backend.circuit.blocker] : ""
            color: Theme.amber
            font.pixelSize: Theme.label + 1
        }
    }

    CircuitCard {
        visible: view.judged && row.circuit !== ""
        circuitId: row && row.circuit ? row.circuit : ""
        Layout.fillWidth: true
    }
    Text {
        visible: view.judged && row.circuit === ""
        text: txt["circuit.fail.noCircuit"]
        color: Theme.textDim
        font.pixelSize: Theme.body
    }
    ColumnLayout {
        visible: view.judged && row.also.length > 0
        Layout.fillWidth: true
        spacing: 0
        Caption { text: txt["circuit.fail.also"]; Layout.bottomMargin: Theme.gap }
        Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
        Repeater {
            model: view.judged ? row.also : []
            delegate: Disclosure {
                id: shared
                required property string modelData
                readonly property var info: (backend.settings.language, backend.circuitInfo(modelData))
                label: info ? info.title : modelData
                summary: info ? info.pin : ""
                expanded: view.openAlso === modelData
                flick: view
                Layout.fillWidth: true
                onToggled: view.openAlso = view.openAlso === modelData ? "" : modelData
                CircuitCard { circuitId: shared.modelData; compact: true }
            }
        }
    }
}
