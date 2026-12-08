import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// backend.ports as selectable rows. The chosen port stays in the list even when it is not
// plugged in, so the choice is never invisible.
Item {
    id: list
    // Rows shown before the list scrolls.
    property int visibleRows: 3

    readonly property var txt: backend.strings
    readonly property string chosen: backend.settings.port
    readonly property int rowGap: 2
    readonly property int rowHeight: 68
    readonly property int emptyHeight: 96
    readonly property var entries: {
        const ports = backend.ports
        if (chosen === "" || ports.some(p => p.device === chosen)) return ports
        return [{ device: chosen, description: "", kind: "", missing: true }, ...ports]
    }

    implicitHeight: entries.length === 0 ? emptyHeight : Math.min(entries.length, visibleRows) * (rowHeight + rowGap) - rowGap

    ListView {
        anchors.fill: parent
        visible: list.entries.length > 0
        model: list.entries
        spacing: list.rowGap
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: contentHeight > height
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        delegate: ListRow {
            id: entry
            required property var modelData
            width: ListView.view.width
            title: modelData.device
            subtitle: modelData.description
            selected: modelData.device === list.chosen
            onTapped: backend.setSetting("port", modelData.device)
            trailing: [
                Text {
                    visible: modelData.missing === true ? !backend.link.connected : modelData.kind !== ""
                    text: modelData.missing === true ? list.txt["connect.ports.absent"]
                          : (modelData.notCar ? list.txt["connect.ports.notCar"] + ", " : "") + (list.txt["connect.kind." + modelData.kind] || "")
                    color: modelData.missing === true ? Theme.amber : modelData.notCar ? Theme.amber : Theme.textFaint
                    font.pixelSize: Theme.caption
                    font.weight: Theme.weightLabel
                    font.letterSpacing: Theme.labelSpacing
                    font.capitalization: Font.AllUppercase
                    anchors.verticalCenter: parent.verticalCenter
                }
            ]
        }
    }

    EmptyState {
        visible: list.entries.length === 0
        anchors.fill: parent
        title: list.txt["connect.ports.empty"]
        body: list.txt["connect.ports.emptyBody"]
    }
}
