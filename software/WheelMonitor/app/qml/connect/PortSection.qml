import QtQuick
import QtQuick.Layouts
import "../components"

// The serial ports found, the port that failed (if any) and, for Bluetooth, how to pick the right one.
ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property string error: backend.link.error
    readonly property string fault: backend.link.portFault
    readonly property bool bluetooth: backend.link.portKind === "bluetooth" || backend.ports.some(p => p.kind === "bluetooth")

    spacing: Theme.gap * 1.5

    RowLayout {
        Layout.fillWidth: true
        Caption { text: section.txt["connect.ports.title"]; Layout.fillWidth: true }
        AppButton {
            compact: true
            kind: "ghost"
            text: section.txt["action.refresh"]
            iconPath: Icons.refreshCw
            onClicked: backend.refreshPorts()
        }
    }

    RowLayout {
        visible: section.fault !== ""
        spacing: Theme.gap * 1.5
        Layout.fillWidth: true
        StatusDot { tone: "fail"; Layout.alignment: Qt.AlignTop; Layout.topMargin: 6 }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Text {
                text: section.fault !== "" ? section.txt["alert." + section.fault + ".title"] : ""
                color: Theme.red
                font.pixelSize: Theme.label + 1
            }
            Text {
                text: section.fault !== "" ? section.txt["health.reason." + section.fault] : ""
                color: Theme.textDim
                font.pixelSize: Theme.label
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            Text {
                text: section.error
                color: Theme.textDim
                font.pixelSize: Theme.label
                wrapMode: Text.WrapAnywhere
                maximumLineCount: 3
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }
    }

    PortList { Layout.fillWidth: true }

    Text {
        visible: section.bluetooth
        text: section.txt["connect.ports.guide"]
        color: Theme.textFaint
        font.pixelSize: Theme.label
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
}
