import QtQuick
import QtQuick.Layouts
import "../components"

// The Drive screen's right-hand slot: one of four views, named by the panel label and cycled by a tap or by the
// parent (the wheel's button 8). Time left is the calm default; the others are trip-computer pages.
Item {
    id: slot
    property int view: 0
    property bool present: false
    property var car
    property var trip: null
    property var lines: []      // under the meter, as the pedals are under the gauge
    property var facts: []
    // The left column's gauge in this slot's body coordinates (the two panels share their top and header): the
    // run-time meter's arc is the gauge's, the same radius at the same height, the facts start level with the pedal
    // lines (factsY), and this trip sits at the foot, by the gears.
    property real gaugeCentreY: 0
    property real gaugeRadius: 0
    property real factsY: 0
    readonly property int tripTimeSize: 56
    signal advance()

    readonly property var txt: backend.strings
    readonly property var viewNames: ["time", "trip", "around", "status"]
    readonly property int viewCount: viewNames.length
    readonly property int bodyHeight: panel.height - panel.padding - body.parent.y

    // A zero or missing figure says nothing and is left out, as on the Logs screen's run summary.
    readonly property var tripRows: [
        { label: txt["drive.trip.distance"], value: tripValue("distanceCm"), text: distanceText(tripValue("distanceCm")) },
        { label: txt["drive.trip.maxSpeed"], value: tripValue("maxSpeedCmS"), text: speedText(tripValue("maxSpeedCmS")) },
        { label: txt["drive.trip.avgSpeed"], value: tripValue("avgSpeedCmS"), text: speedText(tripValue("avgSpeedCmS")) },
        { label: txt["logs.maxForward"], value: tripValue("maxForwardPct"), text: Fmt.num(tripValue("maxForwardPct")) + " " + txt["unit.pct"] },
        { label: txt["logs.maxReverse"], value: tripValue("maxReversePct"), text: Fmt.num(tripValue("maxReversePct")) + " " + txt["unit.pct"] },
        { label: txt["logs.shifts"], value: tripValue("shifts"), text: Fmt.num(tripValue("shifts")) },
        { label: txt["logs.warnings"], value: tripValue("warnings"), text: Fmt.num(tripValue("warnings")), tone: Theme.amber },
        { label: txt["logs.minRear"], value: tripValue("minRearCm"), text: Fmt.num(tripValue("minRearCm")) + " " + txt["unit.cm"] }
    ].filter(row => row.value)

    // The car's own report, one line each; the sensors that are not fitted say nothing.
    readonly property var statusRows: !present ? [] : [
        { label: txt["drive.status.ignition"], text: onOff(car.ignition) },
        { label: txt["lamp.headlight"], text: headlightText() },
        { label: txt["drive.status.turn"], text: turnText() },
        { label: txt["lamp.wiper"], text: txt["wiper." + car.wiper] },
        { label: txt["lamp.brake"], text: onOff(car.brake) },
        { label: txt["lamp.reverse"], text: onOff(car.reverse) },
        { label: txt["drive.status.limit"], text: txt["limit." + car.limit] },
        { label: txt["car.panel.sensors"], text: txt[car.sensorFault ? "drive.status.fault" : "drive.status.ok"], tone: car.sensorFault ? Theme.amber : Theme.text },
        { label: txt["car.sensor.battery"], value: car.batteryMv, text: Fmt.volts(car.batteryMv) + " " + txt["unit.v"], tone: car.batteryStop ? Theme.red : car.batteryWarning ? Theme.amber : Theme.text },
        { label: txt["drive.speed"], value: car.speedCmS, text: speedText(car.speedCmS) }
    ].filter(row => !("value" in row) || (row.value !== null && row.value !== undefined))

    function onOff(on) { return txt[on ? "car.state.on" : "car.state.off"] }
    function headlightText() {
        var mode = txt["headlightMode." + car.headlightMode]
        return car.highBeam ? mode + " \u00B7 " + txt["lamp.highBeam"] : mode
    }
    function turnText() {
        return car.hazard ? txt["lamp.hazard"] : car.left ? txt["car.drive.left"] : car.right ? txt["car.drive.right"] : txt["car.state.off"]
    }
    function tripValue(key) { return trip ? trip[key] : null }
    function speedText(cmS) { return Fmt.num(cmS) + " " + txt["unit.cmS"] }
    function distanceText(cm) {
        return cm >= 100 ? Fmt.num(cm / 100, 1) + " " + txt["drive.trip.unit.m"] : Fmt.num(cm) + " " + txt["unit.cm"]
    }

    opacity: present ? 1 : 0.5
    Behavior on opacity { NumberAnimation { duration: Theme.normal } }

    Rectangle {
        anchors.fill: parent
        radius: Theme.radiusSmall
        color: tap.pressed ? Theme.surfacePressed : hover.hovered ? Theme.surfaceHigh : "transparent"
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler {
        id: tap
        onTapped: slot.advance()
    }

    Panel {
        id: panel
        anchors.fill: parent
        title: slot.txt["drive.view." + slot.viewNames[slot.view]]
        actions: [
            Repeater {
                model: slot.viewCount
                delegate: Item {
                    required property int index
                    width: 18
                    height: 2 * Theme.hairline + Theme.lineGap
                    Rectangle { width: parent.width; height: Theme.hairline; color: Theme.strokeStrong }
                    TwoLines { width: parent.width; opacity: index === slot.view ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.normal } } }
                }
            }
        ]

        Item {
            id: body
            Layout.fillWidth: true
            Layout.preferredHeight: slot.bodyHeight
            clip: true

            // ---- time left ----
            Item {
                anchors.fill: parent
                opacity: slot.view === 0 ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }

                RunMeter {
                    id: ring
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: slot.gaugeCentreY - slot.gaugeRadius - headReach
                    width: 2 * (slot.gaugeRadius + headReach)
                    height: width
                    running: slot.present && slot.car.ignition === true && slot.car.remainingS > 0
                    present: slot.present
                    runTimeS: slot.car.runTimeS
                    remainingS: slot.car.remainingS
                    warnAtS: slot.car.warnAtS
                    stopAtS: slot.car.stopAtS
                }
                Column {
                    id: factGrid
                    objectName: "driveFacts"
                    anchors { left: parent.left; right: parent.right }
                    y: slot.factsY
                    // Whole or not at all: with the camera picture under the slot there may be no room.
                    visible: y + height <= parent.height
                    spacing: Theme.gap
                    Repeater {
                        model: slot.lines
                        delegate: BarLine {
                            required property var modelData
                            width: parent.width
                            label: slot.txt[modelData.key]
                            pct: modelData.pct
                            value: modelData.text
                            unit: slot.txt[modelData.unit]
                            tone: modelData.tone
                            valueColor: modelData.valueTone
                        }
                    }
                    Flow {
                        width: parent.width
                        visible: slot.facts.some(fact => fact.shown)
                        topPadding: Theme.gap * 2
                        spacing: Theme.gap * 3
                        Repeater {
                            model: slot.facts
                            delegate: Readout {
                                required property var modelData
                                width: (parent.width - parent.spacing) / 2
                                visible: modelData.shown
                                label: slot.txt[modelData.key]
                                value: modelData.text
                                unit: slot.txt[modelData.unit]
                                color: modelData.tone
                                size: 40
                                weight: Theme.weightDisplay
                            }
                        }
                    }
                }

                // This trip at a glance, at the foot of the column as the gears are at the foot of the left one: the
                // first three numbers the car has reported, where the camera picture leaves room under the facts.
                Column {
                    id: glance
                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                    visible: !!slot.trip && y >= factGrid.y + factGrid.height + Theme.margin
                    spacing: Theme.gap
                    Caption { text: slot.txt["drive.view.trip"] }
                    InfoRows { width: parent.width; rows: slot.tripRows.slice(0, 3) }
                }
            }

            // ---- this trip ----
            Item {
                anchors.fill: parent
                opacity: slot.view === 1 ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }

                Text {
                    visible: slot.trip === null || slot.trip === undefined
                    text: slot.txt["drive.trip.none"]
                    color: Theme.textFaint
                    font.pixelSize: Theme.body
                }
                Column {
                    visible: !!slot.trip
                    width: parent.width
                    spacing: Theme.pad
                    Text {
                        text: Fmt.clock(slot.tripValue("durationS"))
                        color: Theme.text
                        font.pixelSize: slot.tripTimeSize
                        font.weight: Theme.weightDisplay
                        font.features: { "tnum": 1 }
                    }
                    InfoRows { width: parent.width; rows: slot.tripRows }
                }
            }

            // ---- car status ----
            Item {
                anchors.fill: parent
                opacity: slot.view === 3 ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }

                Text {
                    visible: !slot.present
                    text: slot.txt["car.state.waiting"]
                    color: Theme.textFaint
                    font.pixelSize: Theme.body
                }
                InfoRows { width: parent.width; rows: slot.statusRows }
            }

            // ---- around the car ----
            Column {
                width: parent.width
                spacing: Theme.margin
                opacity: slot.view === 2 ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }

                Readout {
                    width: parent.width
                    label: slot.txt["drive.rear"]
                    value: Fmt.num(slot.present ? slot.car.rearCm : null)
                    unit: slot.txt["unit.cm"]
                    color: Zones.color(slot.car.rearCm, Theme.text)
                    size: Theme.display
                    weight: Theme.weightDisplay
                }
                Readout {
                    width: parent.width
                    visible: slot.present && slot.car.frontCm !== null && slot.car.frontCm !== undefined
                    label: slot.txt["drive.front"]
                    value: Fmt.num(slot.car.frontCm)
                    unit: slot.txt["unit.cm"]
                    color: Zones.color(slot.car.frontCm, Theme.text)
                    size: Theme.display
                    weight: Theme.weightDisplay
                }
            }
        }
    }
}
