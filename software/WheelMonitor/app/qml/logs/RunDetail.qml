import QtQuick
import QtQuick.Layouts
import "../components"
import "runs.js" as Runs

// One run, story first: when it was and how long it lasted, one chart of what the driver did, and
// a line of the figures that matter. Everything else opens under "Details".
ScrollPage {
    id: page
    property var detail
    readonly property var txt: backend.strings
    readonly property var locale: Qt.locale(txt["status.locale"])
    readonly property var started: new Date(detail.started)
    readonly property var trip: detail.trip
    readonly property bool replayingThis: backend.replay.active && backend.replay.name === detail.name
    readonly property bool canReplay: !backend.link.running
    readonly property int chartHeight: 200
    readonly property int rearHeight: 96

    // Figures worth a glance; a zero or missing one says nothing and is left out.
    readonly property var facts: [
        { label: txt["logs.maxForward"], value: tripValue("maxForwardPct"), unit: txt["unit.pct"] },
        { label: txt["logs.maxReverse"], value: tripValue("maxReversePct"), unit: txt["unit.pct"] },
        { label: txt["logs.shifts"], value: tripValue("shifts"), unit: "" },
        { label: txt["logs.warnings"], value: tripValue("warnings"), unit: "", tone: Theme.amber },
        { label: txt["logs.minRear"], value: tripValue("minRearCm"), unit: txt["unit.cm"] }
    ].filter(f => f.value)

    function tripValue(key) { return trip ? trip[key] : null }

    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.pad
        ColumnLayout {
            Layout.fillWidth: true
            spacing: Theme.gap
            Text {
                text: page.locale.toString(page.started, page.txt["logs.dateFormat"])
                color: Theme.text
                font.pixelSize: Theme.title
                font.weight: Font.Light
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            RowLayout {
                spacing: Theme.margin
                Text {
                    text: page.locale.toString(page.started, page.txt["logs.timeFormat"])
                    color: Theme.textDim
                    font.pixelSize: Theme.body
                    font.features: { "tnum": 1 }
                }
                Row {
                    spacing: Theme.gap
                    Text { text: page.txt["logs.duration"]; color: Theme.textFaint; font.pixelSize: Theme.body }
                    Text { text: Fmt.clock(page.detail.durationS); color: Theme.text; font.pixelSize: Theme.body; font.features: { "tnum": 1 } }
                }
                StatusText { visible: page.replayingThis; text: page.txt["status.replay"]; tone: Theme.amber }
            }
        }
        AppButton {
            kind: "primary"
            text: page.txt["logs.replay"]
            iconPath: Icons.play
            enabled: page.canReplay
            onClicked: backend.openRun(page.detail.path)
        }
    }
    Text {
        visible: !page.canReplay
        Layout.topMargin: -Theme.gap * 3
        text: page.txt["logs.disconnectFirst"]
        color: Theme.textFaint
        font.pixelSize: Theme.label
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: Theme.gap * 2
        RunPlot {
            id: main
            detail: page.detail
            first: chart
            last: chart
            ChannelHeader {
                items: [{ label: page.txt["logs.output"], color: Theme.accent },
                        { label: page.txt["logs.steering"], color: Theme.textDim }]
            }
            StripChart {
                id: chart
                Layout.fillWidth: true
                Layout.preferredHeight: page.chartHeight
                minValue: -100; maxValue: 100
                unit: page.txt["unit.pct"]
                series: [{ values: page.detail.output, color: Theme.accent },
                         { values: page.detail.steering, color: Theme.textDim }]
            }
            TimeAxis { Layout.fillWidth: true; durationS: page.detail.durationS }
        }
        Flow {
            Layout.fillWidth: true
            spacing: Theme.margin
            Repeater {
                model: page.facts
                delegate: Row {
                    required property var modelData
                    spacing: Theme.gap
                    Text { text: modelData.label; color: Theme.textFaint; font.pixelSize: Theme.label; anchors.baseline: figure.baseline }
                    Text {
                        id: figure
                        text: modelData.value + (modelData.unit ? " " + modelData.unit : "")
                        color: modelData.tone || Theme.text
                        font.pixelSize: Theme.body
                        font.features: { "tnum": 1 }
                    }
                }
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 0
        Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
        Disclosure {
            Layout.fillWidth: true
            label: page.txt["logs.details"]
            onToggled: expanded = !expanded
            ColumnLayout {
                spacing: Theme.gap * 2
                RunPlot {
                    detail: page.detail
                    first: rearChart
                    last: gearBand
                    ChannelHeader { items: [{ label: page.txt["logs.rear"], color: Theme.textDim }] }
                    StripChart {
                        id: rearChart
                        Layout.fillWidth: true
                        Layout.preferredHeight: page.rearHeight
                        minValue: 0
                        maxValue: Runs.niceMax(page.detail.rear, 100, 50)
                        gridLines: 2
                        unit: page.txt["unit.cm"]
                        series: [{ values: page.detail.rear, color: Theme.textDim }]
                    }
                    ChannelHeader { Layout.topMargin: Theme.gap; items: [{ label: page.txt["logs.gear"], color: "transparent" }] }
                    GearBand {
                        id: gearBand
                        Layout.fillWidth: true
                        t: page.detail.t
                        gear: page.detail.gear
                        durationS: page.detail.durationS
                    }
                    TimeAxis { Layout.fillWidth: true; durationS: page.detail.durationS }
                }
                GearTimes { Layout.fillWidth: true; gearS: page.tripValue("gearS") || ({}) }
                Row {
                    spacing: Theme.gap
                    Text { text: page.txt["logs.frames"]; color: Theme.textFaint; font.pixelSize: Theme.label }
                    Text { text: Fmt.num(page.detail.frames); color: Theme.textDim; font.pixelSize: Theme.label; font.features: { "tnum": 1 } }
                    Text { text: page.detail.name; color: Theme.textFaint; font.pixelSize: Theme.label; leftPadding: Theme.margin }
                }
            }
        }
    }
}
