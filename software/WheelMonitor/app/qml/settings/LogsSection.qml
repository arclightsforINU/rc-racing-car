import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../components"

// Where runs (and the stage 2 camera's video) are recorded and where replay finds them.
ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property var settings: backend.settings
    spacing: 0

    SettingRow {
        title: section.txt["settings.logs.folder"]
        hint: section.txt["settings.logs.hint"]
        divider: false
    }
    Text {
        Layout.fillWidth: true
        text: section.settings.logDir
        color: Theme.text
        font.pixelSize: Theme.body
        wrapMode: Text.WrapAnywhere
    }
    RowLayout {
        Layout.topMargin: Theme.gap * 2
        spacing: Theme.gap
        AppButton {
            text: section.txt["settings.logs.change"]
            iconPath: Icons.folderOpen
            onClicked: dialog.open()
        }
        AppButton {
            text: section.txt["settings.logs.reset"]
            enabled: section.settings.log_folder !== ""
            onClicked: backend.chooseLogFolder("")
        }
    }
    Text {
        Layout.topMargin: Theme.gap * 2
        Layout.fillWidth: true
        text: section.txt["settings.logs.note"]
        color: Theme.textDim
        font.pixelSize: Theme.label
        wrapMode: Text.WordWrap
    }

    FolderDialog {
        id: dialog
        title: section.txt["settings.logs.change"]
        currentFolder: section.settings.logDirUrl
        onAccepted: backend.chooseLogFolder(selectedFolder.toString())
    }
}
