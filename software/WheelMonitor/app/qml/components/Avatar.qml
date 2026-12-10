import QtQuick
import QtQuick.Shapes

// A user's monogram in a thin ring of their colour (Theme.avatarColors[colorIndex]). A guest has
// a dashed faint ring around the user glyph; `selected` adds a copper ring outside.
Item {
    id: avatar
    property string name: ""
    property int colorIndex: 0
    property real size: 64
    property bool selected: false
    property bool guest: false
    readonly property color base: guest ? Theme.textFaint : Theme.avatarColors[colorIndex % Theme.avatarColors.length]
    readonly property real ring: Math.max(1, Math.round(size / 48))

    implicitWidth: size
    implicitHeight: size

    Rectangle {
        anchors.centerIn: parent
        width: avatar.size + 4 * avatar.ring + 6; height: width; radius: width / 2
        color: "transparent"
        border.color: Theme.accent
        border.width: avatar.ring
        opacity: avatar.selected ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
    }
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: avatar.base
            strokeWidth: avatar.ring
            strokeStyle: avatar.guest ? ShapePath.DashLine : ShapePath.SolidLine
            dashPattern: [3, 3]
            fillColor: "transparent"
            PathAngleArc {
                centerX: avatar.width / 2; centerY: avatar.height / 2
                radiusX: (avatar.width - avatar.ring) / 2; radiusY: radiusX
                startAngle: 0; sweepAngle: 360
            }
        }
    }
    Text {
        visible: !avatar.guest
        anchors.centerIn: parent
        text: avatar.name.length ? avatar.name.charAt(0).toUpperCase() : ""
        color: Theme.text
        font.pixelSize: Math.round(avatar.size * 0.4)
        font.weight: Font.Light
    }
    Icon {
        visible: avatar.guest
        anchors.centerIn: parent
        path: Icons.user
        size: avatar.size * 0.44
        color: Theme.textDim
    }
}
