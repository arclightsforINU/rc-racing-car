import QtQuick
import QtQuick.Layouts
import "../components"

// The running trip, replaced by the finished one once the ignition goes off (the car keeps
// backend.lastTrip until the next ignition on starts a new trip, so only one is meaningful at a
// time). Hidden until there is a trip; opened, only the counters that are not zero.
Disclosure {
    id: row
    readonly property var txt: backend.strings
    readonly property var car: backend.car
    // The bridge hands None over as undefined, so a missing trip is tested by truthiness.
    readonly property var finished: backend.lastTrip || null
    readonly property var trip: finished || backend.trip || ({})
    readonly property bool hasTrip: car.ignition || trip.durationS > 0
    readonly property var stats: [
        { name: "car.trip.moving", on: trip.movingS > 0, value: Fmt.clock(trip.movingS), tone: Theme.text },
        { name: "car.trip.maxForward", on: trip.maxForwardPct > 0, value: Fmt.num(trip.maxForwardPct) + " " + txt["unit.pct"], tone: Theme.text },
        { name: "car.trip.maxReverse", on: trip.maxReversePct > 0, value: Fmt.num(trip.maxReversePct) + " " + txt["unit.pct"], tone: Theme.text },
        { name: "car.trip.shifts", on: trip.shifts > 0, value: Fmt.num(trip.shifts), tone: Theme.text },
        { name: "car.trip.warnings", on: trip.warnings > 0, value: Fmt.num(trip.warnings), tone: Theme.amber },
        { name: "car.trip.minRear", on: trip.minRearCm !== null && trip.minRearCm !== undefined, value: Fmt.num(trip.minRearCm) + " " + txt["unit.cm"], tone: Theme.text }
    ]

    visible: hasTrip
    label: txt[finished !== null ? "car.panel.lastTrip" : "car.panel.trip"]
    summary: Fmt.clock(trip.durationS)

    ColumnLayout {
        spacing: Theme.gap
        Repeater {
            model: row.stats.filter(stat => stat.on)
            delegate: DetailLine {
                required property var modelData
                label: row.txt[modelData.name]
                value: modelData.value
                tone: modelData.tone
            }
        }
        GearTimeChart { Layout.fillWidth: true; Layout.topMargin: Theme.gap; gearS: row.trip.gearS }
    }
}
