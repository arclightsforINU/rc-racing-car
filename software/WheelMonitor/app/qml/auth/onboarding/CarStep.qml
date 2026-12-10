import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../components"

StepPage {
    id: step
    title: txt["auth.ob.car.title"]
    subtitle: txt["auth.ob.car.body"]
    skippable: true
    canNext: backend.settings.port !== ""

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.gap

        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: backend.ports.length > 0
            model: backend.ports
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: OptionRow {
                required property var modelData
                width: list.width
                text: modelData.description || modelData.device
                subtitle: modelData.device + " · " + step.txt["auth.ob.car." + modelData.kind]
                selected: backend.settings.port === modelData.device
                onClicked: backend.setSetting("port", modelData.device)
            }
        }
        EmptyState {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: backend.ports.length === 0
            title: step.txt["auth.ob.car.none"]
            body: step.txt["auth.ob.car.noneBody"]
        }
        AppButton {
            text: step.txt["action.refresh"]
            iconPath: Icons.refreshCw
            kind: "ghost"
            compact: true
            onClicked: backend.refreshPorts()
        }
    }
}
