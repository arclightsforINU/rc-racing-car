import QtQuick
import "../components"

// The rear sonar's zones behind the car, in the drawing frame of CarGeometry and the colours of Zones, the line where the car blocks reverse, and an arc at the measured distance. Flat and hairline.
Item {
    id: sonar
    property var rearCm: null

    readonly property bool hasReading: rearCm !== null && rearCm !== undefined
    readonly property bool inRange: hasReading && rearCm <= Zones.rangeCm
    readonly property real cx: 0
    readonly property real cy: CarGeometry.sonarFaceG
    readonly property real halfSpanDeg: 46
    readonly property real centerDeg: 90
    readonly property var zones: [
        { from: 0, to: Zones.nearCm, color: Theme.red },
        { from: Zones.nearCm, to: Zones.farCm, color: Theme.amber },
        { from: Zones.farCm, to: Zones.rangeCm, color: Theme.green }
    ]
    readonly property int zoneIndex: Zones.index(rearCm)
    readonly property color zoneColor: zoneIndex < 0 ? Theme.off : zones[zoneIndex].color
    property real shownCm: inRange ? rearCm : Zones.rangeCm
    Behavior on shownCm { SmoothedAnimation { velocity: 220 } }

    Repeater {
        model: sonar.zones
        delegate: RingBand {
            id: band
            required property var modelData
            required property int index
            cx: sonar.cx; cy: sonar.cy
            innerRadius: CarGeometry.sonarRadius(modelData.from)
            outerRadius: CarGeometry.sonarRadius(modelData.to)
            centerDeg: sonar.centerDeg; halfSpanDeg: sonar.halfSpanDeg
            color: Theme.alpha(modelData.color, index === sonar.zoneIndex ? 0.14 : 0.05)
            Behavior on color { ColorAnimation { duration: Theme.normal } }
        }
    }

    Repeater {
        model: [Zones.nearCm, Zones.farCm, Zones.rangeCm]
        delegate: ArcStroke {
            required property real modelData
            cx: sonar.cx; cy: sonar.cy
            radius: CarGeometry.sonarRadius(modelData)
            startDeg: sonar.centerDeg - sonar.halfSpanDeg; sweepDeg: 2 * sonar.halfSpanDeg
            thickness: 1
            cosmetic: true
            color: Theme.alpha(Theme.textFaint, 0.7)
        }
    }

    ArcStroke {
        cx: sonar.cx; cy: sonar.cy
        radius: CarGeometry.sonarRadius(CarGeometry.rearStopCm)
        startDeg: sonar.centerDeg - sonar.halfSpanDeg; sweepDeg: 2 * sonar.halfSpanDeg
        thickness: 1
        cosmetic: true
        dashed: true
        color: Theme.red
    }

    ArcStroke {
        opacity: sonar.inRange ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        cx: sonar.cx; cy: sonar.cy
        radius: CarGeometry.sonarRadius(sonar.shownCm)
        startDeg: sonar.centerDeg - sonar.halfSpanDeg + 2; sweepDeg: 2 * sonar.halfSpanDeg - 4
        thickness: 3
        cosmetic: true
        color: sonar.zoneColor
    }
}
