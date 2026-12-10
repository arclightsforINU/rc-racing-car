import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// What the car sketch printed (boot, resets, faults), newest last, in monospace.
ColumnLayout {
    id: view
    signal copyRequested(string text)

    readonly property var txt: backend.strings
    readonly property var lines: Health.consoleLines
    readonly property int listHeight: 220

    function asText() { return lines.map(l => l.at + "  " + l.text).join("\n") }

    spacing: Theme.gap

    RowLayout {
        Layout.fillWidth: true
        Text {
            text: view.lines.length === 0 ? "" : view.lines.length + " " + view.txt["diag.console.lines"]
            color: Theme.textFaint
            font.pixelSize: Theme.label
            Layout.fillWidth: true
        }
        AppButton {
            compact: true
            kind: "ghost"
            text: view.txt["diag.console.copy"]
            iconPath: Icons.copy
            enabled: view.lines.length > 0
            onClicked: view.copyRequested(view.asText())
        }
    }

    Item {
        Layout.fillWidth: true
        Layout.preferredHeight: view.listHeight

        ListView {
            id: log
            property bool follow: true
            anchors.fill: parent
            visible: view.lines.length > 0
            // Counted, not listed: the car's lines arrive inside the link map, which is rebuilt constantly.
            model: view.lines.length
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            onContentHeightChanged: if (follow) positionViewAtEnd()
            onMovementEnded: follow = atYEnd
            delegate: RowLayout {
                required property int index
                readonly property var line: view.lines[index]
                width: ListView.view.width
                spacing: Theme.gap * 2
                Text {
                    text: line.at
                    color: Theme.textFaint
                    font.family: Theme.mono
                    font.pixelSize: Theme.label
                    Layout.alignment: Qt.AlignTop
                }
                Text {
                    text: line.text
                    color: Theme.text
                    font.family: Theme.mono
                    font.pixelSize: Theme.label
                    wrapMode: Text.WrapAnywhere
                    Layout.fillWidth: true
                }
            }
        }
        EmptyState {
            visible: view.lines.length === 0
            anchors.fill: parent
            body: view.txt["diag.console.empty"]
        }
    }
}
