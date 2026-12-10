import QtQuick
import "../components"

// Seconds spent in each gear (trip.gearS), as plain text with a swatch for each gear that was used.
Flow {
    id: times
    property var gearS: ({})
    readonly property var txt: backend.strings
    readonly property var used: GearPalette.order.filter(g => (gearS[g] || 0) > 0)
    spacing: Theme.margin

    Repeater {
        model: times.used
        delegate: Row {
            required property string modelData
            spacing: Theme.gap
            Rectangle {
                width: 8; height: 8; radius: 2
                anchors.verticalCenter: parent.verticalCenter
                color: GearPalette.fill(modelData)
                border.color: Theme.textFaint
                border.width: Theme.hairline
            }
            Text {
                text: times.txt["gear." + modelData]
                color: Theme.textDim
                font.pixelSize: Theme.label
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                text: Fmt.clock(times.gearS[modelData])
                color: Theme.text
                font.pixelSize: Theme.label
                font.features: { "tnum": 1 }
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }
}
