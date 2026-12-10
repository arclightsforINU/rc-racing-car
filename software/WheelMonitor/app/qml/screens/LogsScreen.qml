import QtQuick
import QtQuick.Layouts
import "../components"
import "../logs"

Item {
    id: screen
    readonly property var txt: backend.strings
    readonly property var runs: backend.runs
    readonly property var detail: backend.runDetail
    readonly property int listWidth: 320
    property string selectedPath: ""

    // Opening the screen shows the run being replayed, else the newest one; a run that was
    // selected stays selected when the list is refreshed.
    function pick() {
        var kept = runs.find(r => r.path === selectedPath)
        var replayed = runs.find(r => r.name === backend.replay.name)
        var chosen = kept || replayed || runs[0]
        if (!chosen || chosen.path === selectedPath) return
        selectedPath = chosen.path
        backend.selectRun(chosen.path)
    }
    onRunsChanged: pick()
    Component.onCompleted: {
        backend.refreshRuns()
        pick()
    }

    EmptyState {
        visible: screen.runs.length === 0
        anchors { fill: parent; margins: Theme.margin }
        title: screen.txt["logs.empty.title"]
        body: screen.txt["logs.empty.body"]
        LogActions {}
    }

    RunList {
        id: list
        visible: screen.runs.length > 0
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: Theme.margin }
        width: screen.listWidth
        selectedPath: screen.selectedPath
        onSelected: (path) => {
            screen.selectedPath = path
            backend.selectRun(path)
        }
    }

    readonly property bool shown: runs.length > 0 && !!detail && detail.path === selectedPath

    Loader {
        active: screen.shown && screen.detail.error === ""
        anchors { left: list.right; right: parent.right; top: parent.top; bottom: parent.bottom }
        sourceComponent: RunDetail { detail: screen.detail }
    }

    EmptyState {
        visible: screen.shown && screen.detail.error !== ""
        anchors { left: list.right; right: parent.right; top: parent.top; bottom: parent.bottom
                  leftMargin: Theme.margin * 1.5; rightMargin: Theme.margin }
        title: screen.txt["logs.error.title"]
        body: screen.txt["logs.error.body"]
        Text {
            Layout.fillWidth: true
            text: screen.detail ? screen.detail.error : ""
            color: Theme.textFaint
            font.pixelSize: Theme.label
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WrapAnywhere
        }
    }
}
