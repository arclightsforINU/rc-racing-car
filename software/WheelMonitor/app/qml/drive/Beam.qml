import QtQuick
import "../components"

// The light a lamp throws on the ground, seen from above: a fan that is brightest some way ahead of the lamp
// (hotSpot, as a share of the length), where the beam meets the road, then fades with distance; soft at the sides. Switched on, it reaches out from the lamp to its full length;
// switched off, it draws back into the lamp. The item sits on the lamp; direction -1 points forward (up the
// screen), +1 rearward.
//
// The pool is painted on a Canvas because MultiEffect blur does not render offscreen (DESIGN.md 13) and a
// gradient-filled Shape can fade along one axis only. (Canvas putImageData does not show offscreen either.)
Item {
    id: beam
    property bool lit: false
    property color tone: Theme.text
    property real length: 110
    property real startWidth: 8
    property real endWidth: 70
    property real strength: 0.3
    property real hotSpot: 0.3
    property int direction: -1
    property real reach: lit ? 1 : 0
    Behavior on reach { NumberAnimation { duration: beam.lit ? Theme.slow : Theme.normal; easing.type: Easing.InOutCubic } }

    // Across the beam (0 on the axis, 1 at its edge): full to the middle, then a cosine fall to nothing.
    readonly property var edgeStops: [0, 0.45, 0.6, 0.75, 0.9, 1]
    function spread(side) { return side <= 0.45 ? 1 : 0.5 + 0.5 * Math.cos(Math.PI * (side - 0.45) / 0.55) }

    rotation: direction > 0 ? 180 : 0
    transformOrigin: Item.TopLeft
    visible: reach > 0

    Canvas {
        id: pool
        x: -width / 2
        y: -height
        width: Math.ceil(beam.endWidth)
        height: Math.ceil(beam.length)
        opacity: Math.min(1, beam.reach * 2)
        transform: Scale { origin.x: pool.width / 2; origin.y: pool.height; xScale: 0.5 + 0.5 * beam.reach; yScale: beam.reach }

        // One row at a time: across the row a gradient for the soft sides, its level falling with distance.
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            const rgb = [beam.tone.r, beam.tone.g, beam.tone.b].map(c => Math.round(c * 255)).join(",")
            const centre = width / 2
            for (let y = 0; y < height; ++y) {
                const along = (height - y - 0.5) / height                   // 0 at the lamp, 1 at the far end
                const halfWidth = (beam.startWidth + (beam.endWidth - beam.startWidth) * along) / 2
                // Rises over the first few percent (the lamp's own housing); a steady fall to nothing plus the hot spot.
                const hot = Math.exp(-Math.pow((along - beam.hotSpot) / 0.18, 2))
                const level = beam.strength * Math.min(1, along / 0.05) * (0.6 * Math.pow(1 - along, 1.3) + 0.5 * hot)
                const gradient = ctx.createLinearGradient(centre - halfWidth, 0, centre + halfWidth, 0)
                for (const side of beam.edgeStops) {
                    const colour = `rgba(${rgb},${level * beam.spread(side)})`
                    gradient.addColorStop(0.5 - side / 2, colour)
                    gradient.addColorStop(0.5 + side / 2, colour)
                }
                ctx.fillStyle = gradient
                ctx.fillRect(centre - halfWidth, y, 2 * halfWidth, 1)
            }
        }
    }

    onToneChanged: pool.requestPaint()
    onStrengthChanged: pool.requestPaint()
    onHotSpotChanged: pool.requestPaint()
}
