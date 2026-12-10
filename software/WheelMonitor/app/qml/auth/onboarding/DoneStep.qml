import QtQuick
import QtQuick.Layouts
import "../../components"
import ".."

StepPage {
    id: step
    readonly property var user: backend.session.user
    readonly property bool hasFace: !!user && user.hasFace === true
    readonly property var wheel: backend.wheel
    readonly property string port: backend.settings.port
    title: txt["auth.ob.done.title"]
    subtitle: txt["auth.ob.done.body"].replace("%1", user ? user.name : wizard.name)
    nextText: txt["auth.ob.done.finish"]
    canBack: false
    readonly property var rows: [
        { label: txt["auth.ob.done.face"], value: hasFace ? txt["auth.ob.done.faceOn"] : txt["auth.ob.done.faceOff"], on: hasFace },
        { label: txt["auth.ob.done.wheel"], value: wheel.present ? wheel.name : txt["auth.ob.wheel.none"], on: wheel.present },
        { label: txt["auth.ob.done.car"], value: port !== "" ? port : txt["auth.ob.done.carNone"], on: backend.link.connected === true }
    ]

    function activate() { wizard.finish() }

    ColumnLayout {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        spacing: 0
        Repeater {
            model: step.rows
            delegate: ColumnLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 0
                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: Theme.touch + Theme.gap
                    spacing: Theme.gap * 2
                    Caption { text: modelData.label; Layout.preferredWidth: 160 }
                    Rectangle { width: 6; height: 6; radius: 3; color: modelData.on ? Theme.green : Theme.off }
                    Text {
                        text: modelData.value
                        color: Theme.text
                        font.pixelSize: Theme.body
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }
                }
                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: Theme.hairline; color: Theme.stroke }
            }
        }
    }
}
