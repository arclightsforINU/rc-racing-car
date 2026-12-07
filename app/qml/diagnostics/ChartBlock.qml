import QtQuick
import QtQuick.Layouts
import "../components"

// A titled strip chart with a colour legend. series: [{ values, color, label }].
// `mark` is an optional dashed reference line: { value, color, label }.
ColumnLayout {
    id: block
    property string title
    property var series: []
    property real minValue: 0
    property real maxValue: 100
    property var mark: null

    readonly property bool hasData: series.some(s => (s.values || []).some(v => v !== null && v !== undefined))

    spacing: Theme.gap

    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.gap * 2
        Caption { text: block.title; Layout.fillWidth: true }
        // Counted, not listed: the series array is rebuilt on every sample and must not rebuild the legend.
        Repeater {
            model: block.series.length
            delegate: Row {
                required property int index
                spacing: 6
                Rectangle {
                    width: 12; height: Theme.hairline * 2
                    color: block.series[index].color
                    anchors.verticalCenter: parent.verticalCenter
                }
                Text {
                    text: block.series[index].label
                    color: Theme.textDim
                    font.pixelSize: Theme.caption
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }
    }

    Item {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 80
        clip: true

        StripChart {
            id: chart
            anchors.fill: parent
            series: block.series
            minValue: block.minValue
            maxValue: block.maxValue
            marks: block.mark ? [block.mark] : []
        }
        Text {
            visible: block.mark !== null && block.hasData
            x: 4
            y: block.mark ? chart.height * (1 - (block.mark.value - block.minValue) / (block.maxValue - block.minValue)) - height - 2 : 0
            text: block.mark ? block.mark.label : ""
            color: block.mark ? block.mark.color : "transparent"
            font.pixelSize: Theme.caption
        }
        Text {
            visible: !block.hasData
            anchors.centerIn: parent
            text: backend.strings["diag.chart.empty"]
            color: Theme.textFaint
            font.pixelSize: Theme.label + 1
        }
    }
}
