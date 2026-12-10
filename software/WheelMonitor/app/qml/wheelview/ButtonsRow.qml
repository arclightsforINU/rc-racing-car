import QtQuick
import QtQuick.Layouts
import "../components"

// The buttons held down right now, named by what they do, as the one fact; opened, all 13 laid out
// like the wheel.
Disclosure {
    id: row
    readonly property var txt: backend.strings
    readonly property var wheel: backend.wheel
    readonly property int buttonCount: 13
    readonly property int released: 0xFFFF
    // What each button does on the car (wheel_link.h) and in the program (6 to 12, carlink.cockpit). Missing: not used.
    readonly property var jobs: ({
        1: "gearDown", 2: "gearUp", 3: "headlights", 4: "wiper", 5: "hazard", 6: "horn", 7: "screen", 8: "info",
        9: "previousPage", 10: "nextPage", 11: "dismiss", 12: "mute", 13: "ignition"
    })
    // D-pad directions the car uses, by compass index (0 = up, clockwise in 45 deg steps).
    readonly property var dpadJobs: ({ 0: "highBeam", 2: "turnRight", 6: "turnLeft" })
    readonly property int dpadIndex: wheel.dpad === released ? -1 : Math.round(wheel.dpad / 4500) % 8
    readonly property var held: {
        var names = []
        for (var n = 1; n <= buttonCount; ++n)
            if (wheel.buttons & (1 << (n - 1))) names.push(jobs[n] ? n + " " + txt["wheel.job." + jobs[n]] : String(n))
        if (dpadJobs[dpadIndex] !== undefined) names.push(txt["wheel.dpad." + dpadJobs[dpadIndex]])
        return names
    }

    label: txt["wheel.panel.buttons"]
    summary: !wheel.present ? Fmt.none : held.length > 0 ? held.join(" \u00B7 ") : txt["wheel.buttons.none"]
    summaryColor: held.length > 0 ? Theme.accent : Theme.textFaint

    ColumnLayout {
        spacing: Theme.gap
        ButtonsDiagram { Layout.fillWidth: true; jobs: row.jobs; dpadJobs: row.dpadJobs }
    }
}
