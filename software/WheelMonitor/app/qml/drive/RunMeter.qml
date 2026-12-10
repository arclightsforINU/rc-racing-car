import QtQuick
import "../components"

// Run-time meter, the power gauge's twin (Dials): an arc over the same 240 degrees at the same radius that fills
// towards the stop time, copper until the warning time, amber until the stop, red at the stop. The remaining time
// is the number in the middle, the time run under it, where the gauge has its number and caption. While the clock
// runs, a halo of ticks grows in from inside the arc and a light runs along it in the arc's colour, as round the
// face scan; when the clock stops, the halo drains and draws back out.
Item {
    id: dial
    property bool present: false
    property bool running: false
    property real runTimeS: 0
    property real remainingS: 0
    property real warnAtS: 480
    property real stopAtS: 600

    readonly property real lineWidth: 2
    readonly property real size: Math.min(width, height)
    readonly property real headReach: 9         // the tick at the arc's head sticks out this far either side
    readonly property real radius: size / 2 - headReach
    readonly property real cx: width / 2
    readonly property real cy: height / 2
    readonly property color stateColor: runTimeS >= stopAtS ? Theme.red : runTimeS >= warnAtS ? Theme.amber : Theme.accent

    property real shownS: present ? runTimeS : 0
    Behavior on shownS { SmoothedAnimation { velocity: 90 } }
    readonly property real progressDeg: Dials.sweepDeg * Math.max(0, Math.min(1, shownS / stopAtS))

    // Halo: ticks every haloStepDeg along the arc (RadialTick counts its angle from up, the arc from 3 o'clock).
    readonly property real haloStepDeg: 5
    readonly property int haloTicks: Dials.sweepDeg / haloStepDeg + 1
    readonly property real haloStartDeg: Dials.startDeg + 90
    readonly property real haloGap: 3
    readonly property real tickShort: 4
    readonly property real tickLong: 10
    readonly property real haloTail: 90         // degrees of the light's trail
    readonly property int haloLapMs: 3000       // twice the face scan's: it runs all drive long

    property real haloReach: running ? 1 : 0
    Behavior on haloReach { NumberAnimation { duration: Theme.slow; easing.type: Easing.InOutCubic } }
    property real haloHead: haloStartDeg
    NumberAnimation on haloHead {
        running: dial.haloReach > 0 && dial.visible
        loops: Animation.Infinite
        // From the halo's start until the trail has left its end.
        from: dial.haloStartDeg; to: dial.haloStartDeg + Dials.sweepDeg + dial.haloTail
        duration: dial.haloLapMs
    }
    Repeater {
        model: dial.haloReach > 0 ? dial.haloTicks : 0
        delegate: RadialTick {
            required property int index
            x: dial.cx; y: dial.cy
            angle: dial.haloStartDeg + index * dial.haloStepDeg
            baseRadius: dial.radius - dial.headReach - dial.haloGap
            inward: true
            level: dial.haloReach * trailLevel(dial.haloHead, dial.haloTail)
            reach: dial.haloReach
            thickness: dial.lineWidth
            shortLength: dial.tickShort
            longLength: dial.tickLong
            litColor: dial.stateColor
        }
    }

    ArcStroke {
        cx: dial.cx; cy: dial.cy; radius: dial.radius
        startDeg: Dials.startDeg; sweepDeg: Dials.sweepDeg
        thickness: dial.lineWidth
        color: Theme.strokeStrong
    }
    ArcStroke {
        cx: dial.cx; cy: dial.cy; radius: dial.radius
        startDeg: Dials.startDeg + Dials.sweepDeg * dial.warnAtS / dial.stopAtS
        sweepDeg: Dials.sweepDeg * (1 - dial.warnAtS / dial.stopAtS)
        thickness: dial.lineWidth
        color: Theme.alpha(Theme.amber, 0.7)
    }
    ArcStroke {
        visible: dial.present && dial.progressDeg > 0.5
        cx: dial.cx; cy: dial.cy; radius: dial.radius
        startDeg: Dials.startDeg; sweepDeg: dial.progressDeg
        thickness: dial.lineWidth
        color: dial.stateColor
        Behavior on color { ColorAnimation { duration: Theme.normal } }
    }
    Item {
        visible: dial.present
        x: dial.cx; y: dial.cy
        rotation: Dials.startDeg + dial.progressDeg
        Rectangle {
            x: dial.radius - dial.headReach
            y: -height / 2
            width: 2 * dial.headReach
            height: dial.lineWidth
            color: Theme.text
        }
    }

    CentredReading {
        id: reading
        anchors.horizontalCenter: parent.horizontalCenter
        y: dial.cy + Dials.numberDrop(dial.radius) - height / 2
        text: dial.present ? Fmt.clock(dial.remainingS) : Fmt.none
        numberColor: !dial.present ? Theme.textFaint : dial.runTimeS >= dial.stopAtS ? Theme.red : Theme.text
        numberSize: Dials.numberSize(dial.radius)
    }
    Text {
        anchors { horizontalCenter: parent.horizontalCenter; top: reading.bottom; topMargin: Theme.gap }
        visible: dial.present
        text: backend.strings["drive.elapsed"].replace("%1", Fmt.clock(dial.runTimeS))
        color: Theme.textFaint
        font.pixelSize: Theme.label
        font.weight: Theme.weightLabel
        font.letterSpacing: Theme.labelSpacing
    }
}
