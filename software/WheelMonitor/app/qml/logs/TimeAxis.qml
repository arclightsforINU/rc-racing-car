import QtQuick
import "../components"

// Clock labels under a plot that spans `durationS`.
Item {
    id: axis
    property real durationS: 0
    readonly property int ticks: 4

    implicitHeight: 20
    Repeater {
        model: axis.ticks + 1
        delegate: Text {
            required property int index
            readonly property real fraction: index / axis.ticks
            // Slides from left-aligned to right-aligned so no label runs past an edge of the plot.
            x: fraction * (axis.width - width)
            text: Fmt.clock(axis.durationS * fraction)
            color: Theme.textFaint
            font.pixelSize: Theme.caption
            font.features: { "tnum": 1 }
        }
    }
}
