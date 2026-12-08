import QtQuick
import QtQuick.Layouts
import "../components"
import "../settings"

Item {
    id: screen
    readonly property var txt: backend.strings
    readonly property var settings: backend.settings
    readonly property int navWidth: 200
    readonly property var sections: [
        { key: "display", file: "../settings/DisplaySection.qml" },
        { key: "sound", file: "../settings/SoundSection.qml" },
        { key: "wheel", file: "../settings/WheelSection.qml", adminOnly: true },
        { key: "connection", file: "../settings/ConnectionSection.qml", adminOnly: true },
        { key: "camera", file: "../settings/CameraSection.qml", adminOnly: true },
        { key: "logs", file: "../settings/LogsSection.qml", adminOnly: true },
        { key: "accounts", file: "../settings/AccountsSection.qml" },
        { key: "about", file: "../settings/AboutSection.qml" }
    ]
    property int section: 0

    ColumnLayout {
        id: nav
        anchors { left: parent.left; top: parent.top; leftMargin: Theme.margin; topMargin: Theme.margin }
        width: screen.navWidth
        spacing: 0
        Repeater {
            model: screen.sections
            delegate: ChoiceRow {
                required property var modelData
                required property int index
                title: screen.txt["settings.nav." + modelData.key]
                selected: index === screen.section
                divider: false
                onTapped: screen.section = index
            }
        }
    }

    ScrollPage {
        anchors { left: nav.right; right: parent.right; top: parent.top; bottom: parent.bottom }
        maxContentWidth: 880
        spacing: Theme.gap * 2
        Notice {
            visible: screen.settings.problems.length > 0
            Layout.fillWidth: true
            title: screen.txt["settings.problems"] + ": " + screen.settings.problems.join(", ")
        }
        Notice {
            visible: screen.settings.error !== ""
            Layout.fillWidth: true
            title: screen.txt["settings.saveError"] + ": " + screen.settings.error
        }
        Text {
            visible: !sectionLoader.enabled
            text: screen.txt["auth.adminOnly"]
            color: Theme.amber
            font.pixelSize: Theme.label
        }
        Loader {
            id: sectionLoader
            Layout.fillWidth: true
            enabled: !screen.sections[screen.section].adminOnly || backend.session.admin === true
            opacity: enabled ? 1 : 0.5
            source: screen.sections[screen.section].file
            onLoaded: fade.restart()
            NumberAnimation {
                id: fade
                target: sectionLoader.item
                property: "opacity"
                from: 0; to: 1
                duration: Theme.normal
                easing.type: Easing.InOutCubic
            }
        }
    }
}
