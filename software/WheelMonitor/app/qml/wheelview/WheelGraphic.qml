import QtQuick
import QtQuick.Shapes
import "../components"

// A three-spoke sports wheel with a flat bottom in fine strokes, drawn at 300 x 300 and scaled to
// fit. It turns with the steering percent, over a fixed scale whose ticks turn copper from the
// centre to the current position.
Item {
    id: graphic
    property var pct: null          // -100..100, null when no wheel is read

    // Display only: the HID reading is a percent and carries no angle. 135 deg each way is half of
    // the 270 deg lock-to-lock range commonly quoted for the T98; nothing in the program sets it.
    readonly property real fullLockDeg: 135
    readonly property real shown: pct === null || pct === undefined ? 0 : Math.max(-100, Math.min(100, pct))
    property real angle: shown / 100 * fullLockDeg
    Behavior on angle { SmoothedAnimation { velocity: 600; duration: Theme.normal } }

    readonly property int canvas: 300
    readonly property real centre: canvas / 2
    readonly property int tickCount: 21
    readonly property real tickRadius: 126
    readonly property real stroke: 1.5
    // The rim is a band of constant width between two flat-bottomed circles.
    readonly property real outerRadius: 118
    readonly property real outerFlat: 100
    readonly property real innerRadius: 94
    readonly property real innerFlat: 76
    readonly property real stitchRadius: 106
    readonly property real stitchFlat: 88
    readonly property real hubRadius: 34

    function flatCircle(radius, flat) {
        var half = Math.sqrt(radius * radius - flat * flat)
        return "M " + (centre - half) + "," + (centre + flat) + " A " + radius + "," + radius + " 0 1 1 "
            + (centre + half) + "," + (centre + flat) + " Z"
    }

    implicitWidth: 300
    implicitHeight: 300
    opacity: pct === null || pct === undefined ? 0.4 : 1
    Behavior on opacity { NumberAnimation { duration: Theme.normal } }

    Item {
        id: art
        width: graphic.canvas
        height: graphic.canvas
        anchors.centerIn: parent
        scale: Math.min(graphic.width, graphic.height) / graphic.canvas

        Repeater {
            model: graphic.tickCount
            delegate: Item {
                id: tick
                required property int index
                readonly property real at: (index / (graphic.tickCount - 1) * 2 - 1) * 100     // percent of full lock
                readonly property bool major: index % 5 === 0
                readonly property bool lit: at === 0 ? false : (at > 0 ? graphic.shown >= at - 0.01 : graphic.shown <= at + 0.01)
                x: graphic.centre
                y: graphic.centre
                rotation: at / 100 * graphic.fullLockDeg
                Rectangle {
                    x: -width / 2
                    y: -graphic.tickRadius - height
                    width: Theme.hairline
                    height: tick.major ? 12 : 6
                    color: tick.lit ? Theme.accent : Theme.strokeStrong
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
            }
        }

        Item {
            anchors.fill: parent
            rotation: graphic.angle

            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer

                component Outline: ShapePath {
                    property alias outline: svg.path
                    property color line: Theme.textDim
                    strokeColor: line
                    strokeWidth: graphic.stroke
                    fillColor: "transparent"
                    joinStyle: ShapePath.RoundJoin
                    capStyle: ShapePath.RoundCap
                    PathSvg { id: svg }
                }

                Outline { outline: graphic.flatCircle(graphic.outerRadius, graphic.outerFlat) }
                Outline { outline: graphic.flatCircle(graphic.innerRadius, graphic.innerFlat) }
                Outline {
                    outline: graphic.flatCircle(graphic.stitchRadius, graphic.stitchFlat)
                    line: Theme.textFaint
                    strokeWidth: Theme.hairline
                    strokeStyle: ShapePath.DashLine
                    dashPattern: [2, 5]
                }
                // Spokes: two edges each, from the hub to the inner edge of the rim.
                Outline { outline: "M 118,138 L 56,147 M 118,162 L 58,170" }
                Outline { outline: "M 182,138 L 244,147 M 182,162 L 242,170" }
                Outline { outline: "M 136,181 L 132,226 M 164,181 L 168,226" }
                // Hub.
                Outline { outline: "M " + (graphic.centre - graphic.hubRadius) + "," + graphic.centre + " a " + graphic.hubRadius + "," + graphic.hubRadius + " 0 1 0 " + 2 * graphic.hubRadius + ",0 a " + graphic.hubRadius + "," + graphic.hubRadius + " 0 1 0 " + (-2 * graphic.hubRadius) + ",0 Z" }
                Outline {
                    outline: "M " + (graphic.centre - 24) + "," + graphic.centre + " a 24,24 0 1 0 48,0 a 24,24 0 1 0 -48,0 Z"
                    line: Theme.strokeStrong
                    strokeWidth: Theme.hairline
                }
                // Centre mark at twelve o'clock, the one thing that shows the turn.
                Outline {
                    outline: "M " + graphic.centre + "," + (graphic.centre - graphic.outerRadius + 1) + " L " + graphic.centre + "," + (graphic.centre - graphic.innerRadius - 1)
                    line: Theme.accent
                    strokeWidth: 3
                }
                Outline {
                    outline: "M " + graphic.centre + "," + (graphic.centre - 22) + " L " + graphic.centre + "," + (graphic.centre - 12)
                    line: Theme.accent
                    strokeWidth: 2
                }
            }
        }
    }
}
