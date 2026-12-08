import QtQuick
import QtQuick.Layouts
import "../components"

ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    // use: the suffix of the "settings.about.use.*" string.
    readonly property var components: [
        { name: "Pretendard", licence: "OFL-1.1", use: "pretendard" },
        { name: "JetBrains Mono", licence: "OFL-1.1", use: "jetbrainsMono" },
        { name: "Lucide", licence: "ISC", use: "lucide" },
        { name: "Tabler Icons", licence: "MIT", use: "tabler" },
        { name: "Material Design Icons", licence: "Apache-2.0", use: "mdi" },
        { name: "Kenney Interface Sounds", licence: "CC0", use: "kenney" },
        { name: "OpenCV YuNet", licence: "MIT", use: "yunet" },
        { name: "OpenCV SFace", licence: "Apache-2.0", use: "sface" },
        { name: "Qt for Python / PySide6", licence: "LGPLv3", use: "pyside" },
        { name: "pyserial", licence: "BSD", use: "pyserial" },
        { name: "pygame-ce", licence: "LGPL", use: "pygame" },
        { name: "Arduino-ESP32 / ESP-IDF", licence: "LGPL-2.1 / Apache-2.0", use: "espcam" }
    ]
    spacing: Theme.gap * 5

    ColumnLayout {
        Layout.fillWidth: true
        spacing: Theme.gap
        Text {
            text: section.txt["app.name"]
            color: Theme.text
            font.pixelSize: Theme.title
            font.weight: Font.Light
        }
        Text {
            text: section.txt["settings.about.tagline"]
            color: Theme.textDim
            font.pixelSize: Theme.body
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 4
        Text {
            text: section.txt["settings.about.origin"]
            color: Theme.textFaint
            font.pixelSize: Theme.label
            font.weight: Theme.weightLabel
            font.letterSpacing: Theme.labelSpacing
            font.capitalization: Font.AllUppercase
            Layout.bottomMargin: Theme.gap
        }
        Text {
            text: section.txt["settings.about.originBody"]
            color: Theme.text
            font.pixelSize: Theme.body
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
        Text {
            text: section.txt["settings.about.copyright"]
            color: Theme.textDim
            font.pixelSize: Theme.label
            Layout.fillWidth: true
        }
        Text {
            text: section.txt["settings.about.licence"]
            color: Theme.textDim
            font.pixelSize: Theme.label
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 0
        Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
        Disclosure {
            Layout.fillWidth: true
            label: section.txt["settings.about.third"]
            onToggled: expanded = !expanded
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: Theme.margin
                rowSpacing: Theme.gap * 2
                Repeater {
                    model: section.components
                    delegate: ColumnLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        spacing: 2
                        Text { text: modelData.name; color: Theme.text; font.pixelSize: Theme.body; elide: Text.ElideRight; Layout.fillWidth: true }
                        Text {
                            text: section.txt["settings.about.use." + modelData.use] + "   " + modelData.licence
                            color: Theme.textFaint
                            font.pixelSize: Theme.label
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                    }
                }
            }
        }
    }
}
