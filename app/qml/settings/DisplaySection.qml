import QtQuick
import QtQuick.Layouts
import "../components"

ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property var settings: backend.settings
    spacing: 0

    SettingRow {
        title: section.txt["settings.language"]
        Segmented {
            options: [{ value: "ko", label: section.txt["settings.language.ko"] },
                      { value: "en", label: section.txt["settings.language.en"] }]
            value: section.settings.language
            onActivated: (v) => backend.setSetting("language", v)
        }
    }
    SettingRow {
        title: section.txt["settings.theme"]
        hint: section.txt["settings.theme.hint"]
        Segmented {
            options: ["dark", "light", "headlights"].map(v => ({ value: v, label: section.txt["settings.theme." + v] }))
            value: section.settings.theme
            onActivated: (v) => backend.setSetting("theme", v)
        }
    }
    SettingRow {
        title: section.txt["settings.fullscreen"]
        hint: section.txt["settings.fullscreen.hint"]
        divider: false
        AppSwitch {
            checked: section.settings.fullscreen
            onToggled: backend.setSetting("fullscreen", checked)
        }
    }
}
