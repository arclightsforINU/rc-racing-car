pragma Singleton
import QtQuick

// The power gauge and the run-time meter read as a pair: the same arc, open at the foot, and for the same radius
// numbers as large, as far below the centre, with the caption under each the same distance below its number.
QtObject {
    // Degrees clockwise from 3 o'clock.
    readonly property real startDeg: 150
    readonly property real sweepDeg: 240

    function numberSize(radius) { return Math.min(Theme.display, 0.6 * radius + 10) }
    // From the dial's centre down to its number's centre: a little below, as the gauge's arc is open at the foot.
    function numberDrop(radius) { return 0.16 * radius - 9 }
}
