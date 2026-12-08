import QtQuick
import QtQuick.Layouts
import "../components"

// Stage 2 ESP32-CAM.
ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property var settings: backend.settings
    spacing: 0

    SettingRow {
        title: section.txt["settings.camera"]
        hint: section.txt["settings.camera.hint"]
        AppSwitch {
            checked: section.settings.camera
            onToggled: backend.setSetting("camera", checked)
        }
    }
    SettingRow {
        title: section.txt["settings.cameraGreeting"]
        hint: section.txt["settings.cameraGreeting.hint"]
        enabled: section.settings.camera
        AppSwitch {
            checked: section.settings.camera_greeting
            onToggled: backend.setSetting("camera_greeting", checked)
        }
    }
    SettingRow {
        title: section.txt["settings.cameraHost"]
        hint: section.txt["settings.cameraHost.hint"]
        divider: false
        HostField {
            text: section.settings.camera_host
            onCommitted: (value) => {
                backend.setSetting("camera_host", value)
                // Back to what the settings hold, so a value they refused does not stay on screen.
                text = Qt.binding(() => section.settings.camera_host)
            }
        }
    }
}
