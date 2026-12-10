import QtQuick
import QtQuick.Shapes
import "../components"

// A matte tyre seen from above with hairline tread. roll is how far it has rolled (forward positive): the tread
// on top moves up the screen going forward and down going back.
Item {
    id: tyre
    readonly property real w: CarGeometry.wheelWidth
    readonly property real h: 2 * CarGeometry.wheelRadius
    readonly property real treadPitch: 7
    property real roll: 0
    readonly property real treadStart: ((-roll % treadPitch) + treadPitch) % treadPitch

    width: w
    height: h
    transformOrigin: Item.Center

    Shape {
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: Theme.alpha(Theme.textFaint, 0.7)
            strokeWidth: 1
            cosmeticStroke: true
            fillColor: Theme.night ? "#171615" : "#4B4741"
            PathRectangle { x: 0; y: 0; width: tyre.w; height: tyre.h; radius: 5 }
        }
        ShapePath {
            strokeColor: Theme.night ? "#34312D" : "#77716A"
            strokeWidth: 1
            cosmeticStroke: true
            fillColor: "transparent"
            PathSvg {
                path: {
                    var d = ""
                    for (var y = tyre.treadStart; y < tyre.h - 3; y += tyre.treadPitch)
                        if (y > 3) d += "M 4 " + y + " L " + (tyre.w - 4) + " " + y + " "
                    return d
                }
            }
        }
    }
}
