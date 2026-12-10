import QtQuick
import QtQuick.Shapes

// One Icons or Telltales path, tinted. Paths live in a 24x24 box and scale to `size`.
Item {
    id: root
    property string path
    property color color: Theme.text
    property real size: 24
    property bool filled: false
    property real strokeWidth: 1.5

    // Qt's software scene-graph backend (the offscreen platform, and machines without a usable GPU)
    // draws a Shape that lies wholly outside an ancestor's clip, as it would with no clip at all:
    // icons in a scrolled Flickable or a collapsed, clipped panel show through whatever is above.
    // Drawn through a layer the icon is an ordinary textured item and the clip applies (Qt 6.12).
    // The GPU backends clip correctly, so they skip the layer's extra texture per icon. A hidden icon
    // needs no layer, and must not have one: the layer of a hidden icon in a popup that had been open
    // crashed the program when the window was torn down (Qt 6.12, software backend).
    layer.enabled: GraphicsInfo.api === GraphicsInfo.Software && visible

    implicitWidth: size
    implicitHeight: size

    Shape {
        width: 24
        height: 24
        anchors.centerIn: parent
        scale: root.size / 24
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: root.filled ? "transparent" : root.color
            strokeWidth: root.filled ? 0 : root.strokeWidth
            fillColor: root.filled ? root.color : "transparent"
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            PathSvg { path: root.path }
        }
    }
}
