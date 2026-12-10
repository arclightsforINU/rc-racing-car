import QtQuick
import QtQuick.Layouts
import "../components"

// Which wheel is read: the automatic choice (the first one found) or one by name, what the reader
// says about itself and the raw readings.
Disclosure {
    id: row
    readonly property var txt: backend.strings
    readonly property var wheel: backend.wheel
    readonly property string autoChoice: ""    // wheel.choice and the setting use "" for automatic
    readonly property bool choiceMissing: wheel.choice !== autoChoice && wheel.devices.indexOf(wheel.choice) < 0
    readonly property var choices: {
        var list = [{ value: autoChoice, title: txt["wheel.device.auto"], subtitle: txt["wheel.device.autoNote"] }]
        wheel.devices.forEach(name => list.push({ value: name, title: name, subtitle: "" }))
        if (choiceMissing)
            list.push({ value: wheel.choice, title: wheel.choice, subtitle: txt["wheel.device.missing"] })
        return list
    }

    label: txt["wheel.panel.device"]
    summary: wheel.present ? wheel.name : txt["wheel.status.none"]

    ColumnLayout {
        spacing: Theme.gap
        Repeater {
            model: row.choices
            delegate: ListRow {
                required property var modelData
                Layout.fillWidth: true
                title: modelData.title
                subtitle: modelData.subtitle
                selected: modelData.value === wheel.choice
                onTapped: backend.setSetting("wheel", modelData.value)
                trailing: [
                    StatusText {
                        visible: modelData.value !== row.autoChoice && wheel.present && modelData.title === wheel.name
                        text: txt["wheel.device.inUse"]
                        tone: Theme.green
                        size: Theme.label
                    }
                ]
            }
        }
        Text {
            visible: !wheel.present
            text: txt["wheel.device.none"]
            color: Theme.textDim
            font.pixelSize: Theme.body
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
        DetailLine { label: txt["wheel.device.reader"]; value: wheel.backend }
        DetailLine {
            visible: wheel.present
            label: txt["wheel.panel.steering"] + " " + txt["wheel.raw"]
            value: Fmt.num(wheel.steering) + "  " + Fmt.hex4(wheel.steering)
            mono: true
        }
        DetailLine { visible: wheel.present; label: txt["wheel.brake"] + " " + txt["wheel.raw"]; value: Fmt.num(wheel.brakeRaw); mono: true }
        DetailLine { visible: wheel.present; label: txt["wheel.accel"] + " " + txt["wheel.raw"]; value: Fmt.num(wheel.accelRaw); mono: true }
    }
}
