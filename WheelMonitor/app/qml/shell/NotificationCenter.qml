import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// Right-hand drawer: alerts active now, then the history of raised and cleared alerts.
Drawer {
    id: drawer
    readonly property var txt: backend.strings
    readonly property var icons: [Icons.info, Icons.circleAlert, Icons.triangleAlert]
    edge: Qt.RightEdge
    onOpened: Feedback.open()
    onClosed: Feedback.close()
    width: 440
    height: parent ? parent.height : 0
    modal: true
    dim: true
    Overlay.modal: Rectangle { color: Theme.alpha("#000000", Theme.night ? 0.45 : 0.18) }

    background: Rectangle {
        color: Theme.surface
        Rectangle { anchors { left: parent.left; top: parent.top; bottom: parent.bottom } width: Theme.hairline; color: Theme.stroke }
    }

    component Hairline: Rectangle { implicitHeight: Theme.hairline; color: Theme.stroke }

    contentItem: ColumnLayout {
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.pad; Layout.rightMargin: 12
            Layout.topMargin: 20; Layout.bottomMargin: 20
            Text { text: drawer.txt["notifications.title"]; color: Theme.text; font.pixelSize: Theme.title; font.weight: Font.DemiBold; Layout.fillWidth: true }
            IconButton { iconPath: Icons.x; onClicked: drawer.close() }
        }
        // Alerts active now: the level glyph in its colour, a 2 px level edge, and when it was raised.
        Repeater {
            model: backend.alerts
            delegate: Item {
                required property var modelData
                Layout.fillWidth: true
                Layout.leftMargin: Theme.pad; Layout.rightMargin: Theme.pad
                implicitHeight: 60
                Rectangle {
                    anchors { left: parent.left; top: parent.top; bottom: parent.bottom; topMargin: 14; bottomMargin: 14 }
                    width: 2
                    color: Theme.levelColor(modelData.level)
                }
                RowLayout {
                    anchors { fill: parent; leftMargin: 18 }
                    spacing: 14
                    Icon { path: drawer.icons[modelData.level]; color: Theme.levelColor(modelData.level); size: 20 }
                    Text { text: drawer.txt["alert." + modelData.key + ".title"]; color: Theme.text; font.pixelSize: Theme.body; font.weight: Theme.weightLabel; Layout.fillWidth: true; elide: Text.ElideRight }
                    Text { text: Fmt.timeOfDay(modelData.since); color: Theme.textDim; font.pixelSize: Theme.label; font.features: { "tnum": 1 } }
                }
                Hairline { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } }
            }
        }
        Caption {
            Layout.leftMargin: Theme.pad
            Layout.topMargin: 32
            Layout.bottomMargin: 12
            text: drawer.txt["notifications.history"]
        }
        Hairline { Layout.fillWidth: true; Layout.leftMargin: Theme.pad; Layout.rightMargin: Theme.pad }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: Theme.pad; Layout.rightMargin: Theme.pad
            clip: true
            model: backend.history
            delegate: Item {
                required property var modelData
                width: list.width
                height: 56
                RowLayout {
                    anchors.fill: parent
                    spacing: 14
                    Rectangle {
                        implicitWidth: 6; implicitHeight: 6; radius: 3
                        color: modelData.raised ? Theme.levelColor(modelData.level) : Theme.textFaint
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Text { text: drawer.txt["alert." + modelData.key + ".title"]; color: modelData.raised ? Theme.text : Theme.textDim; font.pixelSize: Theme.body; elide: Text.ElideRight; Layout.fillWidth: true }
                        Text { text: modelData.raised ? drawer.txt["notifications.raised"] : drawer.txt["notifications.cleared"]; color: Theme.textFaint; font.pixelSize: Theme.caption }
                    }
                    Text { text: Fmt.timeOfDay(modelData.at); color: Theme.textDim; font.pixelSize: Theme.label; font.features: { "tnum": 1 } }
                }
                Hairline { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } }
            }
            EmptyState {
                anchors.fill: parent
                visible: list.count === 0
                title: drawer.txt["notifications.empty"]
            }
        }
    }
}
