import QtQuick
import QtQuick.Layouts
import "../../components"

StepPage {
    id: step
    title: txt["auth.ob.theme.title"]
    subtitle: txt["auth.ob.theme.body"]
    // Drawn with fixed colours: these show themes other than the applied one.
    readonly property var darkLook: ({ bg: "#0A0A0A", text: "#EFECE8", line: "#3B3733", accent: "#C8946A" })
    readonly property var lightLook: ({ bg: "#F2EFEA", text: "#1B1917", line: "#BDB5AB", accent: "#9C6338" })
    readonly property var themes: [
        { value: "dark", palettes: [darkLook] },
        { value: "light", palettes: [lightLook] },
        { value: "headlights", palettes: [darkLook, lightLook] }
    ]

    RowLayout {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        spacing: Theme.pad
        Repeater {
            model: step.themes
            delegate: ThemeCard {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                text: step.txt["auth.theme." + modelData.value]
                hint: modelData.value === "headlights" ? step.txt["auth.theme.headlightsHint"] : ""
                palettes: modelData.palettes
                selected: backend.settings.theme === modelData.value
                onClicked: backend.setSetting("theme", modelData.value)
            }
        }
    }
}
