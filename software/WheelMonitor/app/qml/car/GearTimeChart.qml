import QtQuick
import QtQuick.Layouts
import "../components"

// Time in each gear the trip used, as thin lines; a full line is the whole trip.
ColumnLayout {
    id: chart
    property var gearS
    readonly property var gears: ["R", "P", "1", "2", "3"]
    readonly property var used: gears.filter(gear => gearS && gearS[gear] > 0)
    readonly property real total: used.reduce((sum, gear) => sum + gearS[gear], 0)

    spacing: Theme.gap

    Repeater {
        model: chart.used
        delegate: RowLayout {
            id: line
            required property string modelData
            readonly property real seconds: chart.gearS[modelData]
            Layout.fillWidth: true
            spacing: Theme.gap * 2
            Text { text: line.modelData; color: Theme.textDim; font.pixelSize: Theme.label; Layout.preferredWidth: 16 }
            LevelBar { Layout.fillWidth: true; fraction: line.seconds / chart.total }
            Text {
                text: Fmt.clock(line.seconds)
                color: Theme.text
                font.pixelSize: Theme.label
                font.features: { "tnum": 1 }
                horizontalAlignment: Text.AlignRight
                Layout.preferredWidth: 44
            }
        }
    }
}
