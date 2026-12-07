import QtQuick
import QtQuick.Layouts
import "../components"

// Shown over the dimmed twin while the car is not present: why, and a way to fix it.
Panel {
    id: card
    signal openConnect()
    readonly property var txt: backend.strings
    readonly property bool linkRunning: backend.link.running === true
    readonly property string reason: linkRunning ? "silent"
                                   : backend.settings.port !== "" ? "portChosen"
                                   : backend.session.admin === true ? "notConnected" : "askAdmin"
    // While the link runs, the fault table names the cause for this kind of port (USB or Bluetooth).
    readonly property string fault: backend.link.portFault || backend.link.carFault || ""

    raised: true
    width: 400

    EmptyState {
        Layout.fillWidth: true
        title: card.txt["drive.offline." + card.reason + ".title"]
        body: card.reason === "silent" && card.fault !== "" ? card.txt["health.reason." + card.fault]
                                                             : card.txt["drive.offline." + card.reason + ".body"]
        RowLayout {
            visible: backend.wheel.present !== true
            Layout.alignment: Qt.AlignHCenter
            spacing: Theme.gap
            Rectangle { Layout.preferredWidth: 6; Layout.preferredHeight: 6; radius: 3; color: Theme.amber }
            Text {
                text: card.txt["status.noWheel"]
                color: Theme.amber
                font.pixelSize: Theme.body
            }
        }
        AppButton {
            Layout.alignment: Qt.AlignHCenter
            kind: "primary"
            text: card.txt["drive.offline.open"]
            onClicked: card.openConnect()
        }
    }
}
