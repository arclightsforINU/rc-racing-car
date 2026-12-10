import QtQuick
import QtQuick.Layouts
import "../../components"
import ".."

// A live pedal or steering bar; a null value reads "--". `centered` fills from the middle for a
// signed value (-100..100).
ColumnLayout {
    id: bar
    property string label
    property var value: null
    property bool centered: false
    readonly property bool live: value !== null
    readonly property real shown: live ? value : 0
    readonly property real span: centered ? 200 : 100
    readonly property real origin: centered ? 100 : 0
    readonly property int trackHeight: 2

    spacing: Theme.gap

    RowLayout {
        Layout.fillWidth: true
        Caption { text: bar.label; Layout.fillWidth: true }
        Text {
            text: bar.live ? (bar.centered ? Fmt.signed(bar.shown) : Fmt.num(bar.shown)) + backend.strings["unit.pct"] : Fmt.none
            color: bar.live ? Theme.text : Theme.textFaint
            font.pixelSize: Theme.body
            font.weight: Theme.weightDisplay
            font.features: { "tnum": 1 }
        }
    }
    Item {
        Layout.fillWidth: true
        Layout.preferredHeight: bar.trackHeight
        Rectangle { anchors.fill: parent; color: Theme.stroke }
        Rectangle {
            readonly property real from: (bar.origin + Math.min(0, bar.centered ? bar.shown : 0)) / bar.span
            readonly property real to: (bar.origin + Math.max(0, bar.shown)) / bar.span
            x: parent.width * from
            width: Math.max(0, parent.width * (to - from))
            height: parent.height
            color: Theme.accent
            Behavior on x { SmoothedAnimation { velocity: 900 } }
            Behavior on width { SmoothedAnimation { velocity: 900 } }
        }
        Rectangle {
            visible: bar.centered
            x: parent.width / 2
            y: -Theme.gap / 2
            width: Theme.hairline; height: parent.height + Theme.gap
            color: Theme.strokeStrong
        }
    }
}
