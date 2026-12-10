import QtQuick
import QtQuick.Layouts
import "../components"

// Refresh the list of runs and open the folder that holds them.
RowLayout {
    id: actions
    readonly property var txt: backend.strings
    spacing: Theme.gap
    AppButton {
        compact: true
        Layout.fillWidth: true
        text: actions.txt["action.refresh"]
        iconPath: Icons.refreshCw
        onClicked: backend.refreshRuns()
    }
    AppButton {
        compact: true
        Layout.fillWidth: true
        text: actions.txt["logs.openFolder"]
        iconPath: Icons.folderOpen
        onClicked: backend.openLogFolder()
    }
}
