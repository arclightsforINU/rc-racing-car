import QtQuick
import QtQuick.Shapes
import "../components"

// A filled annular sector. Angles are screen degrees: 0 = right, 90 = down, clockwise.
Shape {
    id: band
    property real cx: 0
    property real cy: 0
    property real innerRadius: 0
    property real outerRadius: 50
    property real centerDeg: 90
    property real halfSpanDeg: 45
    property color color: Theme.text

    preferredRendererType: Shape.CurveRenderer

    ShapePath {
        strokeColor: "transparent"
        fillColor: band.color
        PathAngleArc {
            centerX: band.cx; centerY: band.cy
            radiusX: band.outerRadius; radiusY: band.outerRadius
            startAngle: band.centerDeg - band.halfSpanDeg; sweepAngle: 2 * band.halfSpanDeg
        }
        PathAngleArc {
            moveToStart: false
            centerX: band.cx; centerY: band.cy
            radiusX: band.innerRadius; radiusY: band.innerRadius
            startAngle: band.centerDeg + band.halfSpanDeg; sweepAngle: -2 * band.halfSpanDeg
        }
    }
}
