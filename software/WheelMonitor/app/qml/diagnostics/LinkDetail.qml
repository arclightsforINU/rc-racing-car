import QtQuick
import QtQuick.Layouts
import "../components"

// Link quality, TX and RX rates against what they should be, and the running counters.
ColumnLayout {
    id: section

    readonly property var txt: backend.strings
    readonly property var link: backend.link
    readonly property bool active: link.running
    readonly property real expectedRxHz: 1000 / FrameLayouts.statusIntervalMs
    readonly property real expectedTxHz: 1000 / (active ? link.intervalMs : backend.settings.interval_ms)
    // The link calls the car silent after 0.5 s (carlink.link.RESPONSE_TIMEOUT_S).
    readonly property int silentAfterMs: 500
    readonly property int statColumns: 4

    readonly property string qualityWord: {
        if (!active) return txt["status.notConnected"]
        if (link.noResponse) return txt["status.carSilent"]
        return txt[link.quality >= 80 ? "diag.quality.good" : link.quality >= 50 ? "diag.quality.fair" : "diag.quality.weak"]
    }

    function age(ms) {
        if (ms === null || ms === undefined) return Fmt.none
        return ms < 1000 ? Fmt.num(ms) + " " + txt["unit.ms"] : Fmt.num(ms / 1000, 1) + " " + txt["unit.s"]
    }

    // [label key, value, colour]
    readonly property var stats: [
        ["diag.stat.txFrames", active ? Fmt.num(link.txFrames) : Fmt.none, Theme.text],
        ["diag.stat.rxFrames", active ? Fmt.num(link.rxFrames) : Fmt.none, Theme.text],
        ["diag.stat.gaps", active ? Fmt.num(link.seqGaps) : Fmt.none, link.seqGaps > 0 ? Theme.amber : Theme.text],
        ["diag.stat.rejected", active ? Fmt.num(link.rejected) : Fmt.none, link.rejected > 0 ? Theme.amber : Theme.text],
        ["diag.stat.txBytes", active ? Fmt.num(link.txBytes) : Fmt.none, Theme.text],
        ["diag.stat.rxBytes", active ? Fmt.num(link.rxBytes) : Fmt.none, Theme.text],
        ["diag.stat.age", active ? age(link.rxAgeMs) : Fmt.none, link.rxAgeMs > silentAfterMs ? Theme.red : Theme.text]
    ]

    spacing: Theme.gap * 4

    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.gap * 6

        Item {
            implicitWidth: 180
            implicitHeight: qualityLabel.implicitHeight + 6 + 44
            Caption { id: qualityLabel; text: section.txt["diag.quality"] }
            Row {
                anchors { top: qualityLabel.bottom; topMargin: 6 }
                spacing: Theme.gap * 1.5
                SignalBars {
                    quality: section.link.quality
                    active: section.active && !section.link.noResponse
                    anchors.verticalCenter: parent.verticalCenter
                }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    Text {
                        text: section.active && !section.link.noResponse ? section.link.quality + "%" : Fmt.none
                        color: text === Fmt.none ? Theme.textFaint : Theme.text
                        font.pixelSize: Theme.title + 6
                        font.weight: Theme.weightDisplay
                        font.features: { "tnum": 1 }
                    }
                    Text {
                        text: section.qualityWord
                        color: section.link.noResponse ? Theme.red : Theme.textDim
                        font.pixelSize: Theme.caption
                    }
                }
            }
        }
        RateMeter { label: section.txt["diag.rate.tx"]; rate: section.link.txHz; target: section.expectedTxHz; active: section.active }
        RateMeter { label: section.txt["diag.rate.rx"]; rate: section.link.rxHz; target: section.expectedRxHz; active: section.active }
    }

    GridLayout {
        columns: section.statColumns
        columnSpacing: Theme.gap * 4
        rowSpacing: Theme.gap * 3
        Layout.fillWidth: true
        // Counted, not listed: the values change on every tick and must not rebuild the cells.
        Repeater {
            model: section.stats.length
            delegate: Item {
                required property int index
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: label.implicitHeight + value.implicitHeight + 6
                Caption { id: label; text: section.txt[section.stats[index][0]]; width: parent.width }
                Text {
                    id: value
                    anchors { top: label.bottom; topMargin: 6 }
                    text: section.stats[index][1]
                    color: section.stats[index][1] === Fmt.none ? Theme.textFaint : section.stats[index][2]
                    font.pixelSize: Theme.heading
                    font.weight: Theme.weightDisplay
                    font.features: { "tnum": 1 }
                }
            }
        }
    }
}
