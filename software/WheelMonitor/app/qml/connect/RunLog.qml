import QtQuick
import QtQuick.Layouts
import "../components"

// The run log file being written while connected.
ColumnLayout {
    id: section

    readonly property var txt: backend.strings
    readonly property string path: backend.link.logPath

    spacing: Theme.gap * 1.5

    RowLayout {
        Layout.fillWidth: true
        Caption { text: section.txt["connect.log.title"]; Layout.fillWidth: true }
        AppButton {
            compact: true
            kind: "ghost"
            text: section.txt["connect.log.open"]
            iconPath: Icons.folderOpen
            onClicked: backend.openLogFolder()
        }
    }
    Text {
        text: section.path !== "" ? section.path : section.txt["connect.log.idle"]
        color: section.path !== "" ? Theme.textDim : Theme.textFaint
        font.pixelSize: Theme.label
        elide: Text.ElideMiddle
        Layout.fillWidth: true
    }
    Text {
        visible: backend.link.logError !== ""
        text: backend.link.logError
        color: Theme.red
        font.pixelSize: Theme.label
        wrapMode: Text.WrapAnywhere
        maximumLineCount: 2
        elide: Text.ElideRight
        Layout.fillWidth: true
    }
}
