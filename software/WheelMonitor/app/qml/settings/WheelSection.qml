import QtQuick
import QtQuick.Layouts
import "../components"

ColumnLayout {
    id: section
    readonly property var txt: backend.strings
    readonly property string choice: backend.settings.wheel
    readonly property var devices: backend.wheel.devices
    // A chosen wheel that is unplugged stays in the list, so the choice is never invisible.
    readonly property var names: choice === "" || devices.indexOf(choice) >= 0 ? devices : devices.concat([choice])
    spacing: 0

    component Choice: ChoiceRow {
        id: choiceRow
        property string device: ""
        readonly property bool inUse: device !== "" && backend.wheel.present && backend.wheel.name === device
        hanging: true
        selected: section.choice === device
        onTapped: backend.setSetting("wheel", device)
        trailing: [ StatusText { visible: choiceRow.inUse; text: section.txt["settings.wheel.inUse"]; tone: Theme.green } ]
    }

    Choice {
        device: ""
        title: section.txt["settings.wheel.auto"]
        subtitle: section.txt["settings.wheel.autoHint"]
    }
    Repeater {
        model: section.names
        delegate: Choice {
            required property string modelData
            device: modelData
            title: modelData
            subtitle: section.devices.indexOf(modelData) >= 0 ? "" : section.txt["settings.wheel.missing"]
        }
    }
    Text {
        visible: section.devices.length === 0
        Layout.topMargin: Theme.gap * 2
        text: section.txt["settings.wheel.none"]
        color: Theme.textFaint
        font.pixelSize: Theme.label
    }
}
