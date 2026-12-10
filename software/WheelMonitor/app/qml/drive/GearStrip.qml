import QtQuick
import "../components"

// R P 1 2 3 as plain characters; the engaged gear is large, in the text colour, marked by the two lines.
Item {
    id: strip
    property string gear: ""
    readonly property var gears: ["R", "P", "1", "2", "3"]
    readonly property int current: gears.indexOf(gear)
    readonly property real cellWidth: width / gears.length
    readonly property real markWidth: 28
    // count: the glyphs are made after this is first read.
    readonly property Item engaged: current >= 0 && glyphs.count > current ? glyphs.itemAt(current) : null
    // The lines' centre on the engaged glyph's strokes, to the nearest half pixel: there they are a pixel wider, so
    // their ends still fall on whole pixels.
    readonly property real markCentre: engaged === null ? 0 : Math.round(2 * (engaged.x + engaged.inkCentre)) / 2

    implicitHeight: 80

    Repeater {
        id: glyphs
        model: strip.gears
        delegate: Text {
            id: label
            required property string modelData
            required property int index
            readonly property bool engaged: index === strip.current
            // Centred on its cell by its strokes, not its advance: a glyph's side bearings differ, R's and 1's by a
            // pixel or more. Text is drawn on whole pixels, so x is rounded rather than left to fall to one.
            readonly property real inkCentre: ink.tightBoundingRect.x + ink.tightBoundingRect.width / 2
            TextMetrics { id: ink; font: label.font; text: label.text }
            x: Math.round((index + 0.5) * strip.cellWidth - inkCentre)
            y: (strip.height - Theme.gap * 2 - height) / 2
            text: modelData
            color: engaged ? Theme.text : Theme.textFaint
            font.pixelSize: engaged ? 44 : Theme.heading
            font.weight: engaged ? Theme.weightDisplay : Font.Normal
            Behavior on color { ColorAnimation { duration: Theme.normal } }
        }
    }
    TwoLines {
        visible: strip.engaged !== null
        width: strip.markWidth + 2 * (strip.markCentre % 1)
        x: strip.markCentre - width / 2
        y: strip.height - height
        Behavior on x { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
    }
}
