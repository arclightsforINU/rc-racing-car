import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "runs.js" as Runs

// Every recorded run, newest first, as a hairline list. The selected run carries the two-lines
// mark; the one being replayed says so.
ColumnLayout {
    id: list
    property string selectedPath: ""
    signal selected(string path)
    readonly property var txt: backend.strings
    readonly property var locale: Qt.locale(txt["status.locale"])

    spacing: 0
    Panel {
        Layout.fillWidth: true
        title: list.txt["logs.runs"]
        actions: [ Text { text: backend.runs.length; color: Theme.textFaint; font.pixelSize: Theme.label; font.features: { "tnum": 1 } } ]
    }
    ListView {
        id: view
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        model: backend.runs
        ScrollBar.vertical: SlimScrollBar {}
        delegate: ChoiceRow {
            id: runRow
            required property var modelData
            readonly property var started: Runs.startOf(modelData.name)
            width: ListView.view.width
            title: started ? list.locale.toString(started, list.txt["logs.listFormat"]) : modelData.name
            subtitle: Runs.sizeText(modelData.sizeKb)
            selected: modelData.path === list.selectedPath
            onTapped: list.selected(modelData.path)
            trailing: [ StatusText {
                visible: backend.replay.name === runRow.modelData.name
                text: list.txt["status.replay"]
                tone: Theme.amber
            } ]
        }
    }
    LogActions { Layout.fillWidth: true; Layout.topMargin: Theme.gap * 2 }
}
