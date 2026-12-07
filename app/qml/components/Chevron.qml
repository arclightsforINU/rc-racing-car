import QtQuick

// A chevron pointing down, drawn with two thin rectangles so it rotates and scales freely.
Item {
    id: chevron
    property color color: Theme.textFaint
    property real size: 16
    property real thickness: Theme.hairline * 1.5

    implicitWidth: size
    implicitHeight: size

    Rectangle { x: 0; y: chevron.height * 0.35; width: chevron.width * 0.65; height: chevron.thickness; color: chevron.color; rotation: 40; transformOrigin: Item.Left }
    Rectangle { x: chevron.width; y: chevron.height * 0.35; width: chevron.width * 0.65; height: chevron.thickness; color: chevron.color; rotation: 140; transformOrigin: Item.Left }
}
