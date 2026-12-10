import QtQuick
import QtQuick.Layouts
import "../components"

// The lamps that are on, as the one fact; opened, the headlight mode, the wiper step and every lamp.
Disclosure {
    id: row
    readonly property var txt: backend.strings
    readonly property var car: backend.car
    readonly property var modeKeys: ["off", "on", "auto"]
    readonly property var wiperSteps: [0, 1, 2]
    // car.headlight is the lamp itself: in "auto" it follows the light sensor, so it can differ from the mode.
    readonly property var lamps: [
        { name: "lamp.highBeam", on: car.highBeam, tone: Theme.blue },
        { name: "lamp.left", on: car.left, tone: Theme.green },
        { name: "lamp.right", on: car.right, tone: Theme.green },
        { name: "lamp.hazard", on: car.hazard, tone: Theme.red },
        { name: "lamp.brake", on: car.brake, tone: Theme.red },
        { name: "lamp.reverse", on: car.reverse, tone: Theme.text }
    ]
    readonly property var onNames: [{ name: "lamp.headlight", on: car.headlight }, { name: "lamp.wiper", on: car.wiper > 0 }]
        .concat(lamps).filter(lamp => lamp.on).map(lamp => txt[lamp.name])

    label: txt["car.panel.lights"]
    summary: onNames.length > 0 ? onNames.join(" \u00B7 ") : txt["car.lights.allOff"]
    summaryColor: onNames.length > 0 ? Theme.text : Theme.textDim

    function stateText(on) { return txt[on ? "car.state.on" : "car.state.off"] }

    component ControlLine: RowLayout {
        property string name
        property string stateText
        property bool on: false
        property var options: []
        property var value
        Layout.fillWidth: true
        spacing: Theme.gap * 2
        Text { text: parent.name; color: Theme.textDim; font.pixelSize: Theme.body; Layout.preferredWidth: 96 }
        StatusText { text: parent.stateText; tone: parent.on ? Theme.green : Theme.textFaint; size: Theme.label }
        Item { Layout.fillWidth: true }
        ModeStrip { options: parent.options; value: parent.value }
    }

    ColumnLayout {
        spacing: Theme.gap
        ControlLine {
            name: txt["lamp.headlight"]
            stateText: row.stateText(car.headlight)
            on: car.headlight
            options: row.modeKeys.map(key => ({ value: key, label: txt["headlightMode." + key] }))
            value: car.headlightMode
        }
        ControlLine {
            name: txt["lamp.wiper"]
            stateText: row.stateText(car.wiper > 0)
            on: car.wiper > 0
            options: row.wiperSteps.map(step => ({ value: step, label: txt["wiper." + step] }))
            value: car.wiper
        }
        GridLayout {
            Layout.fillWidth: true
            Layout.topMargin: Theme.gap
            columns: 2
            rowSpacing: Theme.gap
            columnSpacing: Theme.gap * 2
            Repeater {
                model: row.lamps
                delegate: StatusText {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    text: row.txt[modelData.name]
                    tone: modelData.on ? modelData.tone : Theme.textFaint
                    size: Theme.label
                }
            }
        }
    }
}
