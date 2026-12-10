import QtQuick
import QtQuick.Layouts
import "../components"

// How to reach the camera: its network name and password, and a button that joins it. Joining
// takes the laptop off its current network, so the cost is stated beside the button and asked
// again before anything happens.
ColumnLayout {
    id: join
    readonly property var txt: backend.strings
    property var cam: ({})

    readonly property var wifi: cam.wifi
    readonly property bool busy: wifi.state === "joining"
    // wifi state -> [text key, colour]; "failed" also shows the tool's own text.
    readonly property var outcomes: ({
        joining: { key: "camera.wifi.joining", color: Theme.textDim },
        joined: { key: "camera.wifi.joined", color: Theme.green },
        failed: { key: "camera.wifi.failed", color: Theme.red },
        unsupported: { key: "camera.wifi.unsupported", color: Theme.amber }
    })
    readonly property var outcome: outcomes[wifi.state]

    spacing: Theme.gap * 2

    Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }

    RowLayout {
        Layout.alignment: Qt.AlignHCenter
        spacing: Theme.gap * 5
        Repeater {
            model: [
                { label: "camera.wifi.network", value: join.cam.ssid },
                { label: "camera.wifi.password", value: join.cam.password }
            ]
            delegate: ColumnLayout {
                required property var modelData
                spacing: 2
                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: join.txt[modelData.label]
                    color: Theme.textFaint
                    font.pixelSize: Theme.label
                    font.weight: Theme.weightLabel
                    font.letterSpacing: Theme.labelSpacing
                    font.capitalization: Font.AllUppercase
                }
                Text { Layout.alignment: Qt.AlignHCenter; text: modelData.value; color: Theme.text; font.pixelSize: Theme.heading }
            }
        }
    }

    AppButton {
        Layout.alignment: Qt.AlignHCenter
        text: join.txt["camera.wifi.join"]
        enabled: !join.busy && backend.session.admin === true
        onClicked: app.confirm({
            title: join.txt["camera.wifi.confirm.title"], body: join.txt["camera.wifi.confirm.body"],
            confirmText: join.txt["camera.wifi.confirm.action"], danger: false,
            onConfirm: function () { backend.joinCameraWifi() }
        })
    }
    Text {
        Layout.fillWidth: true
        text: join.txt["camera.wifi.warning"]
        color: Theme.textDim
        font.pixelSize: Theme.label
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
    }
    Text {
        Layout.fillWidth: true
        visible: join.outcome !== undefined
        text: join.outcome ? join.txt[join.outcome.key] + (wifi.detail !== "" ? ": " + wifi.detail : "") : ""
        color: join.outcome ? join.outcome.color : Theme.textDim
        font.pixelSize: Theme.body
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
    }
}
