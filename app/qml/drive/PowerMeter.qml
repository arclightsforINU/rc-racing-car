import QtQuick
import "../components"

// Arc gauge for the car's output in percent of the full ESC range: reverse to the left of zero, forward to the right.
// `value` moves the gauge (the lamp check drives it past the real output); `output` is what the number says.
Item {
    id: meter
    property real value: 0
    property var output: null
    property var capPct: null         // the most the car puts out in this gear, after the max output setting
    property var gearCapPct: null     // the gear's own cap
    property var maxOutputPct: null   // capPct as the car reports it; null from a sketch that does not
    property bool reverse: false
    property bool present: true

    // The scale covers every gear cap (R 30, 1st 25, 2nd 35, 3rd 50, carlink.car_rules) with some margin.
    readonly property real minPct: -40
    readonly property real maxPct: 60
    readonly property real tickStepPct: 5
    readonly property real labelStepPct: 20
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
        model: Math.round((meter.maxPct - meter.minPct) / meter.tickStepPct) + 1
        delegate: Item {
            id: tick
            required property int index
            readonly property real pct: meter.minPct + index * meter.tickStepPct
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
        model: Math.round((meter.maxPct - meter.minPct) / meter.labelStepPct) + 1
        delegate: Text {
            required property int index
            readonly property real pct: meter.minPct + index * meter.labelStepPct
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
        visible: meter.capSignedPct !== 0
        text: meter.maxOutputPct === null || meter.maxOutputPct === undefined
              ? meter.txt["limit.gear"] + " " + Math.abs(meter.capSignedPct) + meter.txt["unit.pct"]
              : meter.txt[meter.maxOutputPct < meter.gearCapPct ? "drive.maxOutputOfGear" : "drive.maxOutput"]
                    .replace("%1", meter.maxOutputPct).replace("%2", meter.gearCapPct)
        color: Theme.textFaint
        font.pixelSize: Theme.label
        font.weight: Theme.weightLabel
        font.letterSpacing: Theme.labelSpacing
    }
}
