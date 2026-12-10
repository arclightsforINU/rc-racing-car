import QtQuick
import QtQuick.Layouts
import "../components"

// Channels stacked on one time axis (`content` goes into a column). While this run is being
// replayed a hairline cursor follows the replay position across all of them.
Item {
    id: plot
    property var detail
    default property alias content: channels.data
    readonly property real durationS: Math.max(detail.durationS, 0.001)
    readonly property bool replayingThis: backend.replay.active && backend.replay.name === detail.name
    // The cursor spans the channels, not the axis labels below them.
    property Item first
    property Item last

    Layout.fillWidth: true
    implicitHeight: channels.implicitHeight

    ColumnLayout {
        id: channels
        width: parent.width
        spacing: Theme.gap
    }
    Rectangle {
        visible: plot.replayingThis && plot.first !== null && plot.last !== null
        x: Math.min(1, backend.replay.positionS / plot.durationS) * plot.width
        y: plot.first ? plot.first.y : 0
        width: Theme.hairline
        height: plot.first && plot.last ? plot.last.y + plot.last.height - plot.first.y : 0
        color: Theme.text
    }
}
