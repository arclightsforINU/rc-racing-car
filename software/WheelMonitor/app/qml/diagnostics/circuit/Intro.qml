import QtQuick
import QtQuick.Layouts
import "../../components"

// Before the first step: what the check does, and why it cannot start when it cannot.
Item {
    readonly property var txt: backend.strings
    readonly property var cc: backend.circuit

    EmptyState {
        anchors.fill: parent
        title: txt["circuit.intro.title"]
        body: txt["circuit.intro.body"]
        Text {
            visible: cc.blocker !== ""
            Layout.preferredWidth: 360
            text: cc.blocker !== "" ? txt["circuit.blocker." + cc.blocker] : ""
            color: Theme.amber
            font.pixelSize: Theme.body
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }
        AppButton {
            Layout.preferredWidth: 360
            kind: "primary"
            text: txt["circuit.entry.start"]
            enabled: cc.blocker === ""
            onClicked: backend.circuitStart()
        }
    }
}
