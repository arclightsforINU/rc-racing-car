import QtQuick

// One tick of a ring of them around this item's position, at angle (degrees clockwise from up), standing on
// baseRadius and pointing out from the centre, or in towards it: the longer and brighter the higher its level
// (0 to 1), and grown out by reach (0, gone, to 1). The face scan's ring and the run-time meter's halo are made of these.
Item {
    id: tick
    property real angle: 0
    property real baseRadius: 0
    property bool inward: false
    property real level: 0
    property real reach: 1
    property color litColor: Theme.accent
    property color restColor: Theme.strokeStrong
    property real thickness: 2
    property real shortLength: 6
    property real longLength: 14

    // The level a light gives this tick as it runs clockwise round the ring, its head at headDeg, fading out
    // over tailDeg behind it.
    function trailLevel(headDeg, tailDeg) {
        var behind = (headDeg - angle + 360) % 360
        return behind < tailDeg ? Math.pow(1 - behind / tailDeg, 1.6) : 0
    }

    rotation: angle
    Rectangle {
        x: -tick.thickness / 2
        y: -tick.baseRadius - (tick.inward ? 0 : height)
        width: tick.thickness
        height: tick.reach * (tick.shortLength + (tick.longLength - tick.shortLength) * tick.level)
        radius: width / 2
        color: tick.level > 0 ? tick.litColor : tick.restColor
        opacity: tick.reach * (tick.level > 0 ? 0.35 + 0.65 * tick.level : 1)
    }
}
