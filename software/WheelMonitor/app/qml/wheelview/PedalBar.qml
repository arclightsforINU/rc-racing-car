import QtQuick
import QtQuick.Layouts
import "../components"

// One pedal as a thin vertical line filled from the bottom, with its percent below. A pedal that is
// not read shows an empty line and dashes, never 0.
ColumnLayout {
    id: pedal
    property string label
    property var pct: null          // 0..100
    property real barHeight: 200

    readonly property bool known: pct !== null && pct !== undefined
    readonly property int barWidth: 3
    readonly property var marks: [0, 25, 50, 75, 100]

    spacing: Theme.gap * 2

    Caption { text: pedal.label; Layout.alignment: Qt.AlignHCenter }
    Item {
        Layout.preferredWidth: 24
        Layout.preferredHeight: pedal.barHeight
        Layout.alignment: Qt.AlignHCenter
        Rectangle {
            id: track
            x: (parent.width - width) / 2
            width: pedal.barWidth
            height: parent.height
            color: Theme.strokeStrong
        }
        Rectangle {
            property real smooth: pedal.known ? pedal.pct : 0
            Behavior on smooth { SmoothedAnimation { velocity: 400; duration: Theme.normal } }
            x: track.x
            width: pedal.barWidth
            height: parent.height * Math.max(0, Math.min(100, smooth)) / 100
            anchors.bottom: parent.bottom
            color: Theme.accent
        }
        Repeater {
            model: pedal.marks
            delegate: Rectangle {
                required property int modelData
                x: track.x + pedal.barWidth + 4
                y: (track.height - Theme.hairline) * (1 - modelData / 100)
                width: modelData % 50 === 0 ? 8 : 4
                height: Theme.hairline
                color: Theme.strokeStrong
            }
        }
    }
    Readout {
        value: pedal.known ? Fmt.num(pedal.pct) : Fmt.none
        widest: "100"
        unit: "%"
        size: Theme.title
        weight: Theme.weightDisplay
        align: Text.AlignHCenter
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: implicitWidth
        Layout.preferredHeight: implicitHeight
    }
}
