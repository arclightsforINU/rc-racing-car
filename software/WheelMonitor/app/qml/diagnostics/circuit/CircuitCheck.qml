import QtQuick
import QtQuick.Layouts
import "../../components"
import "format.js" as Format

// The circuit check wizard, one question per screen, drawn over the Diagnostics page. It lives only
// while that page is shown: leaving the page destroys it, which ends the check (the test frames stop).
Item {
    id: root

    readonly property var txt: backend.strings
    readonly property var cc: backend.circuit
    // A row of the results page opened for its details; null otherwise.
    property var inspected: null
    readonly property bool failing: inspected !== null || cc.phase === "failed"
    readonly property var screens: ({
        idle: "Intro.qml", confirm: "LiftConfirm.qml", wait: "OutputStep.qml", run: "OutputStep.qml",
        ask: "OutputStep.qml", sense: "SensorStep.qml", results: "ResultsView.qml"
    })
    readonly property real progress: cc.stepCount > 0 ? (cc.stepNumber - (cc.phase === "failed" ? 0 : 1)) / cc.stepCount : 0

    Component.onDestruction: backend.circuitLeave()

    Rectangle { anchors.fill: parent; color: Theme.bg }
    MouseArea { anchors.fill: parent }

    Item {
        id: header
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: Theme.margin }
        height: Theme.touch
        RowLayout {
            anchors.fill: parent
            spacing: Theme.gap * 3
            Caption { text: root.txt["circuit.entry.title"] }
            Text {
                visible: root.cc.active && root.cc.stepCount > 0
                text: Format.fill(root.txt["circuit.progress"], [root.cc.stepNumber, root.cc.stepCount])
                color: Theme.textDim
                font.pixelSize: Theme.label
                font.features: { "tnum": 1 }
            }
            LevelBar {
                visible: root.cc.active && root.cc.stepCount > 0
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignVCenter
                fraction: root.progress
            }
            Item { visible: !(root.cc.active && root.cc.stepCount > 0); Layout.fillWidth: true }
            AppButton {
                kind: "ghost"
                text: root.cc.active ? root.txt["circuit.action.abort"] : root.txt["circuit.action.done"]
                onClicked: backend.circuitLeave()
            }
        }
    }

    Loader {
        anchors { left: parent.left; right: parent.right; top: header.bottom; bottom: parent.bottom }
        active: !root.failing
        source: root.screens[root.cc.phase] || ""
        Connections {
            target: root.failing ? null : parent.item
            ignoreUnknownSignals: true
            function onInspect(row) { root.inspected = row }
        }
    }
    FailureView {
        anchors { left: parent.left; right: parent.right; top: header.bottom; bottom: parent.bottom }
        visible: root.failing
        row: root.inspected !== null ? root.inspected : root.cc.failure
        live: root.inspected === null
        onClosed: root.inspected = null
    }
}
