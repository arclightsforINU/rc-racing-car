import QtQuick
import QtQuick.Shapes
import "../camera"
import "../components"

// The car camera as a small picture in the corner of the Drive screen: the camera's proportions, a hairline border and
// no shadow. A tap opens the Camera page. `reserve` is the height the picture takes while it is shown, for the layout
// above it to make room.
Item {
    id: picture
    property var cam
    property bool shown: false
    signal opened()

    readonly property real aspect: cam.width && cam.height ? cam.width / cam.height : 4 / 3
    readonly property real reserve: shown ? height + 2 * Theme.gap : 0

    height: width / aspect
    opacity: shown ? 1 : 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: Theme.normal } }

    Rectangle { anchors.fill: parent; color: "#000000" }
    FrameImage {
        anchors.fill: parent
        source: picture.shown && picture.cam.frame > 0 ? "image://camera/live/" + picture.cam.frame : ""
    }
    Rectangle {
        anchors.fill: parent
        color: Theme.alpha("#000000", 0.25)
        opacity: tap.pressed ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }

    // The picture is square-cornered: this paints the window colour outside a rounded rectangle to round it, since
    // clipping to a radius and effect masks are not available (DESIGN.md rule 13).
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            id: outline
            readonly property real r: Theme.radius
            readonly property real w: picture.width
            readonly property real h: picture.height
            fillColor: Theme.bg
            strokeColor: "transparent"
            fillRule: ShapePath.OddEvenFill
            startX: 0; startY: 0
            PathLine { x: outline.w; y: 0 }
            PathLine { x: outline.w; y: outline.h }
            PathLine { x: 0; y: outline.h }
            PathLine { x: 0; y: 0 }
            PathMove { x: outline.r; y: 0 }
            PathLine { x: outline.w - outline.r; y: 0 }
            PathArc { x: outline.w; y: outline.r; radiusX: outline.r; radiusY: outline.r }
            PathLine { x: outline.w; y: outline.h - outline.r }
            PathArc { x: outline.w - outline.r; y: outline.h; radiusX: outline.r; radiusY: outline.r }
            PathLine { x: outline.r; y: outline.h }
            PathArc { x: 0; y: outline.h - outline.r; radiusX: outline.r; radiusY: outline.r }
            PathLine { x: 0; y: outline.r }
            PathArc { x: outline.r; y: 0; radiusX: outline.r; radiusY: outline.r }
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: Theme.radius
        color: "transparent"
        border.color: Theme.stroke
        border.width: Theme.hairline
    }

    HoverHandler { cursorShape: Qt.PointingHandCursor }
    TapHandler {
        id: tap
        onTapped: { Feedback.open(); picture.opened() }
    }
}
