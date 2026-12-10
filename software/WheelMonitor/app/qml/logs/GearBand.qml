import QtQuick
import "../components"
import "runs.js" as Runs

// The gear over the run as one thin band, one segment per stretch in a gear.
Item {
    id: band
    property var t: []
    property var gear: []
    property real durationS: 0
    readonly property var segments: Runs.gearSegments(t, gear, durationS)
    readonly property real span: Math.max(durationS, 0.001)
    readonly property int gap: 1
    readonly property int labelMinWidth: 20

    implicitHeight: 20
    Repeater {
        model: band.segments
        delegate: Rectangle {
            required property var modelData
            x: modelData.from / band.span * band.width
            width: Math.max(1, (modelData.to - modelData.from) / band.span * band.width - band.gap)
            height: band.height
            radius: 2
            color: GearPalette.fill(modelData.gear)
            Text {
                visible: parent.width >= band.labelMinWidth
                anchors.centerIn: parent
                text: modelData.gear
                color: GearPalette.ink(modelData.gear)
                font.pixelSize: Theme.caption
                font.weight: Theme.weightLabel
            }
        }
    }
}
