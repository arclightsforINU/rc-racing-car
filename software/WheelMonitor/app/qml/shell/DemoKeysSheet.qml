import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// The demo build's keyboard map (backend.demo.keys, from app/demo.py), opened and closed with F1.
Popup {
    id: sheet
    readonly property var txt: backend.strings
    readonly property var groups: ["drive", "car", "program", "world"]

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(760, parent.width - 2 * Theme.margin)
    modal: true
    focus: true
    padding: 0
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    Overlay.modal: Rectangle { color: Theme.scrim }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.normal } }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast } }
    background: Item {}

    contentItem: Panel {
        raised: true
        implicitHeight: col.implicitHeight + 2 * padding
        ColumnLayout {
            id: col
            Layout.fillWidth: true
            spacing: Theme.gap * 2
            Text {
                text: sheet.txt["demo.keys.title"]
                color: Theme.text
                font.pixelSize: Theme.heading
                font.weight: Font.DemiBold
            }
            Text {
                Layout.fillWidth: true
                text: sheet.txt["demo.keys.body"]
                color: Theme.textDim
                font.pixelSize: Theme.body
                wrapMode: Text.WordWrap
            }
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: Theme.margin * 2
                rowSpacing: Theme.margin
                Repeater {
                    model: sheet.groups
                    delegate: ColumnLayout {
                        id: group
                        required property string modelData
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.alignment: Qt.AlignTop
                        spacing: Theme.gap
                        Caption { text: sheet.txt["demo.group." + group.modelData] }
                        Repeater {
                            model: backend.demo.keys.filter(k => k.group === group.modelData)
                            delegate: RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: Theme.gap * 1.5
                                Rectangle {
                                    Layout.preferredWidth: 52; Layout.preferredHeight: 24
                                    radius: Theme.radiusSmall
                                    color: "transparent"
                                    border.color: Theme.strokeStrong
                                    border.width: Theme.hairline
                                    Text {
                                        anchors.centerIn: parent
                                        text: modelData.caption
                                        color: Theme.textDim
                                        font.pixelSize: Theme.label
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: sheet.txt["demo.key." + modelData.action]
                                    color: Theme.text
                                    font.pixelSize: Theme.body
                                    elide: Text.ElideRight
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
