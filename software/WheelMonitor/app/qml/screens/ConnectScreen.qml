import QtQuick
import QtQuick.Layouts
import "../components"
import "../connect"

// Can I drive? The answer large, then only what blocks it. Port, link settings and the run log
// are one tap away under "Connection".
ScrollPage {
    id: page

    readonly property var txt: backend.strings
    readonly property int gap: 32

    // The text column stays readable on a wide window.
    maxContentWidth: 1120
    gutter: Theme.margin
    spacing: gap

    Checks { id: checks }

    ReadinessLine {
        checks: checks
        Layout.fillWidth: true
        onConnectRequested: backend.connectCar()
        onDisconnectRequested: app.disconnect()
    }

    Panel {
        visible: checks.blockers.length > 0
        title: page.txt["connect.fix.title"]
        Layout.fillWidth: true
        spacing: 0
        Repeater {
            model: checks.blockers.length
            delegate: BlockerRow {
                required property int index
                readonly property var result: checks.blockers[index]
                tone: result.tone
                title: page.txt["connect.row." + result.key]
                value: result.value
                detail: result.detail
                Layout.fillWidth: true
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 0
        Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
        Disclosure {
            label: page.txt["connect.detail.title"]
            summary: backend.settings.port === "" ? page.txt["connect.detail.none"]
                     : backend.settings.port + ", " + backend.link.baud + " " + page.txt["connect.baud.unit"]
            flick: page
            Layout.fillWidth: true
            onToggled: expanded = !expanded
            ColumnLayout {
                id: linkBlock
                spacing: page.gap
                // The port and link settings are configuration (admins); the run log folder is for everyone.
                readonly property bool canConfigure: backend.session.admin === true
                Text {
                    visible: !linkBlock.canConfigure
                    text: page.txt["auth.adminOnly"]
                    color: Theme.amber
                    font.pixelSize: Theme.label
                }
                RowLayout {
                    spacing: page.gap
                    PortSection {
                        enabled: linkBlock.canConfigure
                        opacity: enabled ? 1 : 0.5
                        Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.alignment: Qt.AlignTop
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.alignment: Qt.AlignTop
                        spacing: page.gap
                        LinkSettings { enabled: linkBlock.canConfigure; opacity: enabled ? 1 : 0.5; Layout.fillWidth: true }
                        RunLog { Layout.fillWidth: true }
                    }
                }
            }
        }
    }
}
