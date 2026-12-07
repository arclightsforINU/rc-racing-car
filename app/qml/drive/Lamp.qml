import QtQuick
import QtQuick.Shapes
import "../components"

// One 5 mm LED seen from above: a flat lens, an outline when dark and filled in the lamp's colour when lit.
Item {
    id: lamp
    property color tone: Theme.text
    property bool lit: false
    property real lensRadius: CarGeometry.lampRadius
    property real level: lit ? 1 : 0
    Behavior on level { NumberAnimation { duration: Theme.fast } }

    Shape {
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: Theme.alpha(Theme.textFaint, 0.8)
            strokeWidth: 1
            cosmeticStroke: true
            fillColor: "transparent"
            PathAngleArc { centerX: 0; centerY: 0; radiusX: lamp.lensRadius; radiusY: lamp.lensRadius; startAngle: 0; sweepAngle: 360 }
        }
        ShapePath {
            strokeColor: "transparent"
            fillColor: lamp.tone
            PathAngleArc {
                centerX: 0; centerY: 0
                radiusX: lamp.lensRadius * lamp.level; radiusY: lamp.lensRadius * lamp.level
                startAngle: 0; sweepAngle: 360
            }
        }
    }
}
