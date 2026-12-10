import QtQuick
import QtQuick.Layouts
import "../components"

// Time since the ignition went on against the car's own limits: a warning, then a stop. The
// sentence under it appears only once a limit is reached.
ColumnLayout {
    id: block
    readonly property var txt: backend.strings
    readonly property var car: backend.car
    readonly property real warnFraction: car.warnAtS / car.stopAtS
    readonly property real fraction: car.present ? Math.min(1, car.runTimeS / car.stopAtS) : 0
    readonly property color tone: car.timeStop ? Theme.red : car.timeWarning ? Theme.amber : Theme.accent
    readonly property string noteKey: car.timeStop ? "car.run.noteStop" : "car.run.noteWarn"
    readonly property bool limitReached: car.present && (car.timeStop || car.timeWarning)
    readonly property int tickHeight: 8

    spacing: Theme.gap

    Caption { text: txt["car.panel.runTime"] }
    RowLayout {
        Layout.fillWidth: true
        Readout {
            value: car.present ? Fmt.clock(car.runTimeS) : Fmt.none
            size: Theme.title
            weight: Theme.weightDisplay
        }
        Item { Layout.fillWidth: true }
        Text {
            text: car.present ? Fmt.clock(car.remainingS) + " " + txt["car.run.left"] : Fmt.none
            color: block.limitReached ? block.tone : Theme.textDim
            font.pixelSize: Theme.body
            font.features: { "tnum": 1 }
        }
    }
    Item {
        id: gauge
        Layout.fillWidth: true
        Layout.preferredHeight: block.tickHeight + Theme.gap * 3
        LevelBar {
            id: line
            width: parent.width
            fraction: block.fraction
            tone: block.tone
            visible: car.present
        }
        Rectangle { visible: !car.present; width: parent.width; height: line.implicitHeight; color: Theme.strokeStrong }
        Repeater {
            model: [
                { at: block.warnFraction, seconds: car.warnAtS },
                { at: 1, seconds: car.stopAtS }
            ]
            delegate: Item {
                required property var modelData
                x: gauge.width * modelData.at
                y: line.height
                Rectangle { x: -Theme.hairline; width: Theme.hairline; height: block.tickHeight; color: Theme.strokeStrong }
                Text {
                    // Right-aligned to its tick so the two labels never meet.
                    x: -implicitWidth
                    y: block.tickHeight + Theme.gap / 2
                    text: Fmt.clock(modelData.seconds)
                    color: Theme.textFaint
                    font.pixelSize: Theme.caption
                    font.features: { "tnum": 1 }
                }
            }
        }
    }
    Text {
        visible: block.limitReached
        text: txt[block.noteKey].replace("%2", Fmt.clock(car.stopAtS))
        color: block.tone
        font.pixelSize: Theme.body
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
}
