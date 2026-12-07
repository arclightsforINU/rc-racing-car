pragma Singleton
import QtQuick
import "../components"

// Categorical colours for data that is not a status: the byte groups of a frame and the plot lines.
// Muted and warm-compatible so they sit beside the copper; none of them is a status colour, and the
// copper itself stays the main value.
QtObject {
    readonly property color slate: Theme.night ? "#8FA3BD" : "#4A6283"
    readonly property color sage: Theme.night ? "#8DAE96" : "#3F6B50"
    readonly property color mauve: Theme.night ? "#B493A8" : "#7F4D68"

    readonly property var kinds: ({
        marker: Theme.textFaint,
        counter: slate,
        state: sage,
        value: mauve,
        check: Theme.textDim
    })
    // Legend order.
    readonly property var kindOrder: ["marker", "counter", "state", "value", "check"]
}
