import QtQuick
import "../components"

// Arc gauge for the car's output in percent of the full ESC range (all the battery and motor give): reverse to the
// left of zero, forward to the right.
// `value` moves the gauge (the lamp check drives it past the real output); `output` is what the number says.
Item {
    id: meter
    property real value: 0
    property var output: null
    property var capPct: null         // the most the car puts out in this gear: its share of the max output
    property var maxOutputPct: null   // the max output the car's potentiometer sets; null where it is not reported
    property var rangePct: [-60, 100] // the scale: what the car can reach at that max output (carlink.views.gauge_range_pct)
    property bool reverse: false
    property bool present: true

    readonly property real minPct: rangePct[0]
    readonly property real maxPct: rangePct[1]
    // Numbers every 5, 10 or 20, the finest that puts at most five on the forward side; four ticks to a number.
    // Ticks and numbers count from zero, so an end of the scale that falls between them carries none.
    readonly property real labelStepPct: [5, 10, 20].find(step => maxPct / step <= 5) || 20
    readonly property real tickStepPct: labelStepPct / 4
    readonly property real startDeg: Dials.startDeg
    readonly property real sweepDeg: Dials.sweepDeg
    readonly property real lineWidth: 2

    // The 240 degree arc leaves its bottom open, so the gauge is 0.86 as high as it is wide.
    readonly property real heightRatio: 0.86
    readonly property real size: Math.min(width, height / heightRatio)
    readonly property real radius: size / 2 - 16
    readonly property real tickOuter: radius - 10
    readonly property real cx: width / 2
    readonly property real cy: size / 2
    readonly property var txt: backend.strings

    property real shown: value
    Behavior on shown { SmoothedAnimation { velocity: 220 } }

    function angleOf(pct) {
        var clamped = Math.max(minPct, Math.min(maxPct, pct))
        return startDeg + sweepDeg * (clamped - minPct) / (maxPct - minPct)
    }
    readonly property real zeroDeg: angleOf(0)
    readonly property real valueDeg: angleOf(shown)
    readonly property bool filled: present && Math.abs(valueDeg - zeroDeg) > 0.5
    readonly property real capSignedPct: capPct === null || capPct === undefined ? 0 : (reverse ? -capPct : capPct)
    readonly property bool maxOutputKnown: maxOutputPct !== null && maxOutputPct !== undefined

    // The multiples of `step` the scale covers, from its reverse end.
    function stepsOf(step) {
        var first = Math.ceil(minPct / step - 1e-6)
        return { first: first, count: Math.floor(maxPct / step + 1e-6) - first + 1 }
    }
    readonly property var ticks: stepsOf(tickStepPct)
    readonly property var labels: stepsOf(labelStepPct)

    ArcStroke {
        cx: meter.cx; cy: meter.cy; radius: meter.radius
        startDeg: meter.startDeg; sweepDeg: meter.sweepDeg
        thickness: meter.lineWidth
        color: Theme.strokeStrong
    }
    ArcStroke {
        visible: meter.filled
        cx: meter.cx; cy: meter.cy; radius: meter.radius
        startDeg: Math.min(meter.zeroDeg, meter.valueDeg); sweepDeg: Math.abs(meter.valueDeg - meter.zeroDeg)
        thickness: meter.lineWidth
        color: Theme.accent
    }

    Repeater {
        model: meter.ticks.count
        delegate: Item {
            id: tick
            required property int index
            readonly property real pct: (meter.ticks.first + index) * meter.tickStepPct
            readonly property bool major: Math.abs(pct / meter.labelStepPct - Math.round(pct / meter.labelStepPct)) < 1e-6
            x: meter.cx; y: meter.cy
            rotation: meter.angleOf(pct)
            Rectangle {
                x: meter.tickOuter - (tick.major ? 8 : 4)
                y: -height / 2
                width: tick.major ? 8 : 4
                height: Theme.hairline
                color: Theme.textFaint
            }
        }
    }
    Repeater {
        model: meter.labels.count
        delegate: Text {
            required property int index
            readonly property real pct: (meter.labels.first + index) * meter.labelStepPct
            readonly property real labelRadius: meter.tickOuter - 8 - 14
            x: meter.cx + labelRadius * Math.cos(meter.angleOf(pct) * Math.PI / 180) - width / 2
            y: meter.cy + labelRadius * Math.sin(meter.angleOf(pct) * Math.PI / 180) - height / 2
            text: Fmt.num(pct)
            color: Theme.textFaint
            font.pixelSize: Theme.label
            font.features: { "tnum": 1 }
        }
    }

    // The gear cap: a short mark outside the arc.
    Item {
        visible: meter.capSignedPct !== 0
        x: meter.cx; y: meter.cy
        rotation: meter.angleOf(meter.capSignedPct)
        Rectangle {
            x: meter.radius + 5
            y: -height / 2
            width: 9
            height: meter.lineWidth
            color: Theme.textDim
        }
    }

    // The pointer: a line across the arc at the value.
    Item {
        visible: meter.present
        x: meter.cx; y: meter.cy
        rotation: meter.valueDeg
        Rectangle {
            x: meter.radius - 9
            y: -height / 2
            width: 18
            height: meter.lineWidth
            color: Theme.text
        }
    }

    CentredReading {
        id: reading
        readonly property bool known: meter.output !== null && meter.output !== undefined
        anchors.horizontalCenter: parent.horizontalCenter
        y: meter.cy + Dials.numberDrop(meter.radius) - height / 2
        text: Fmt.num(meter.output)
        numberColor: known ? Theme.text : Theme.textFaint
        numberSize: Dials.numberSize(meter.radius)
        unit: known ? meter.txt["unit.pct"] : ""
        unitSize: Theme.heading
    }
    Text {
        anchors { horizontalCenter: parent.horizontalCenter; top: reading.bottom; topMargin: Theme.gap }
        // The max output wherever the car reports it, and the gear's cap where the gear may use less of it.
        readonly property real gearCap: Math.abs(meter.capSignedPct)
        visible: meter.maxOutputKnown || gearCap > 0
        text: !meter.maxOutputKnown
              ? meter.txt["limit.gear"] + " " + gearCap + meter.txt["unit.pct"]
              : meter.txt[gearCap > 0 && gearCap < meter.maxOutputPct ? "drive.maxOutputOfGear" : "drive.maxOutput"]
                    .replace("%1", meter.maxOutputPct).replace("%2", gearCap)
        color: Theme.textFaint
        font.pixelSize: Theme.label
        font.weight: Theme.weightLabel
        font.letterSpacing: Theme.labelSpacing
    }
}
