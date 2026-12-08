pragma Singleton
import QtQuick
import "../components"

// One muted tone per gear, shared by the gear band and the time-per-gear list. The forward gears
// step up through the warm greys with their output cap, P is barely there and R is the only copper,
// kept weak. `ink` is the text colour that reads on each fill.
QtObject {
    readonly property var order: ["R", "P", "1", "2", "3"]

    function fill(gear) {
        return {
            "R": Theme.alpha(Theme.accent, 0.55), "P": Theme.stroke,
            "1": Theme.strokeStrong, "2": Theme.textFaint, "3": Theme.textDim
        }[gear]
    }
    function ink(gear) {
        return { "R": Theme.text, "P": Theme.textDim, "1": Theme.text, "2": Theme.text, "3": Theme.bg }[gear]
    }
}
