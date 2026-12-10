import QtQuick
import QtQuick.Shapes
import "../components"

// A stroked circular arc. Angles are screen degrees: 0 = right, 90 = down, clockwise.
// `cosmetic` keeps the line width in screen pixels when a parent scales the drawing.
Shape {
    id: arc
    property real cx: 0
    property real cy: 0
    property real radius: 50
    property real startDeg: 0
    property real sweepDeg: 90
    property color color: Theme.text
    property real thickness: 2
    property bool dashed: false
    property bool cosmetic: false

    preferredRendererType: Shape.CurveRenderer

    ShapePath {
        strokeColor: arc.color
        strokeWidth: arc.thickness
        cosmeticStroke: arc.cosmetic
        fillColor: "transparent"
        capStyle: ShapePath.FlatCap
        strokeStyle: arc.dashed ? ShapePath.DashLine : ShapePath.SolidLine
        dashPattern: [4, 4]
        PathAngleArc {
            centerX: arc.cx; centerY: arc.cy
            radiusX: arc.radius; radiusY: arc.radius
            startAngle: arc.startDeg; sweepAngle: arc.sweepDeg
        }
    }
}
