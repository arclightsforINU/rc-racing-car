import QtQuick
import QtQuick.Layouts
import "../components"

// The last 30 s of what the car does and what the wheel asks for, three charts side by side.
RowLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property var series: backend.series
    // carlink.car_rules.REAR_STOP_CM: in reverse, this close or closer, the car blocks output.
    readonly property int rearStopCm: 15
    readonly property int rearRangeCm: 200
    readonly property int chartHeight: 200

    spacing: Theme.gap * 5

    ChartBlock {
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.preferredHeight: section.chartHeight
        title: section.txt["diag.chart.drive"]
        minValue: -100
        maxValue: 100
        series: [
            { values: section.series.output || [], color: Theme.accent, label: section.txt["diag.field.output"] },
            { values: section.series.steering || [], color: DiagColors.slate, label: section.txt["diag.field.steer"] }
        ]
    }
    ChartBlock {
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.preferredHeight: section.chartHeight
        title: section.txt["diag.chart.pedals"]
        series: [
            { values: section.series.accel || [], color: Theme.accent, label: section.txt["diag.field.accel"] },
            { values: section.series.brake || [], color: DiagColors.mauve, label: section.txt["diag.field.brake"] }
        ]
    }
    ChartBlock {
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.preferredHeight: section.chartHeight
        title: section.txt["diag.chart.rear"]
        minValue: 0
        maxValue: section.rearRangeCm
        mark: ({ value: section.rearStopCm, color: Theme.red, label: section.txt["diag.chart.stop"] })
        series: [{ values: section.series.rear || [], color: Theme.accent, label: section.txt["diag.field.rear"] }]
    }
}
