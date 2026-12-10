import QtQuick
import "../../components"

// A thin ring around one glyph: the quiet hero of a step that has no live content.
Item {
    id: ring
    property string iconPath
    property color tone: Theme.accent
    property real size: 120
    readonly property real glyphRatio: 0.4

    implicitWidth: size
    implicitHeight: size

    Rectangle {
        anchors.fill: parent
        radius: width / 2
        color: "transparent"
        border.color: Theme.strokeStrong
        border.width: Theme.hairline
    }
    Icon {
        anchors.centerIn: parent
        path: ring.iconPath
        size: ring.size * ring.glyphRatio
        strokeWidth: 1.2
        color: ring.tone
    }
}
