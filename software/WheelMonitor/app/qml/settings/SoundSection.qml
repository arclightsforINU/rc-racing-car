import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property var settings: backend.settings
    readonly property int valueWidth: 72
    spacing: 0

    SettingRow {
        title: section.txt["settings.volume"]
        hint: section.txt["settings.volume.hint"]
        AppSlider {
            id: master
            from: 0; to: 100; stepSize: 1
            snapMode: Slider.SnapAlways
            value: section.settings.volume
            onMoved: backend.setSetting("volume", value)
        }
        Text {
            width: section.valueWidth
            anchors.verticalCenter: parent.verticalCenter
            horizontalAlignment: Text.AlignRight
            text: Math.round(master.value) + section.txt["unit.pct"]
            color: Theme.text
            font.pixelSize: Theme.body
            font.features: { "tnum": 1 }
        }
    }
    SettingRow {
        title: section.txt["settings.driveSound"]
        Segmented {
            options: ["electric", "electric_soft", "engine", "off"].map(v => ({ value: v, label: section.txt["settings.driveSound." + v] }))
            value: section.settings.drive_sound
            onActivated: (v) => backend.setSetting("drive_sound", v)
        }
    }
    SettingRow {
        title: section.txt["settings.driveVolume"]
        hint: section.txt["settings.driveVolume.hint"]
        AppSlider {
            id: engine
            from: 0; to: 100; stepSize: 1
            snapMode: Slider.SnapAlways
            value: section.settings.drive_volume
            onMoved: backend.setSetting("drive_volume", value)
        }
        Text {
            width: section.valueWidth
            anchors.verticalCenter: parent.verticalCenter
            horizontalAlignment: Text.AlignRight
            text: Math.round(engine.value) + section.txt["unit.pct"]
            color: Theme.text
            font.pixelSize: Theme.body
            font.features: { "tnum": 1 }
        }
    }
    SettingRow {
        title: section.txt["settings.touchSounds"]
        divider: false
        AppSwitch {
            checked: section.settings.touch_sounds
            onToggled: backend.setSetting("touch_sounds", checked)
        }
    }
}
