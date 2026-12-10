import QtQuick
import QtQuick.Layouts
import "../components"

// Every subsystem the backend reports: dot and word for the state, then what it says. Parts the car
// says are not fitted stay in the list, faint.
ColumnLayout {
    id: list
    readonly property var txt: backend.strings
    readonly property int rowHeight: 36
    readonly property int nameWidth: 180
    readonly property int stateWidth: 120

    spacing: 0

    // Counted, not listed: the list is rebuilt whenever the backend republishes it.
    Repeater {
        model: Health.items.length
        delegate: Item {
            id: row
            required property int index
            readonly property var item: Health.items[index]
            readonly property bool absent: item.state === "off"
            Layout.fillWidth: true
            implicitHeight: list.rowHeight
            opacity: absent ? 0.7 : 1

            RowLayout {
                anchors.fill: parent
                spacing: Theme.gap * 1.5
                StatusDot { tone: row.item.state }
                Text {
                    text: Health.name(row.item)
                    color: row.absent ? Theme.textFaint : Theme.text
                    font.pixelSize: Theme.label + 1
                    elide: Text.ElideRight
                    Layout.preferredWidth: list.nameWidth
                }
                Text {
                    text: list.txt["health.state." + row.item.state] || row.item.state
                    color: Tone.loud(row.item.state) ? Tone.color(row.item.state) : row.absent ? Theme.textFaint : Theme.textDim
                    font.pixelSize: Theme.label + 1
                    Layout.preferredWidth: list.stateWidth
                }
                Text {
                    text: Health.detail(row.item)
                    color: Theme.textDim
                    font.pixelSize: Theme.label + 1
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
            }
        }
    }
}
