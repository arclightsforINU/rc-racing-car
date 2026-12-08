import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../components"
import ".."

// The car's button map in a sheet; a button lights up while it is held.
Popup {
    id: sheet
    readonly property var txt: backend.strings
    readonly property var wheel: backend.wheel
    // See DESIGN.md: a wheel button number, or a D-pad direction.
    readonly property var mapping: [
        { chip: "1", key: "gearDown", bit: 0 }, { chip: "2", key: "gearUp", bit: 1 },
        { chip: "3", key: "headlights", bit: 2 }, { chip: "4", key: "wiper", bit: 3 },
        { chip: "5", key: "hazard", bit: 4 }, { chip: "13", key: "ignition", bit: 12 },
        { icon: Icons.chevronUp, key: "highBeam", compass: [0] },
        { icon: Icons.moveHorizontal, key: "signals", compass: [1, 3] },
        { chip: "6", key: "horn", bit: 5 }, { chip: "7", key: "view", bit: 6 },
        { chip: "8", key: "info", bit: 7 }, { chip: "9", key: "previousPage", bit: 8 },
        { chip: "10", key: "nextPage", bit: 9 }, { chip: "11", key: "dismiss", bit: 10 },
        { chip: "12", key: "mute", bit: 11 }
    ]

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 520
    modal: true
    focus: true
    padding: 0
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    Overlay.modal: Rectangle { color: Theme.scrim }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.normal } }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast } }
    background: Item {}
    onOpened: Feedback.open()
    onClosed: Feedback.close()

    WheelKeys { id: dpad; enabled: false }

    contentItem: Panel {
        raised: true
        implicitHeight: col.implicitHeight + 2 * padding
        ColumnLayout {
            id: col
            Layout.fillWidth: true
            spacing: Theme.gap
            Text {
                text: sheet.txt["auth.ob.wheel.map"]
                color: Theme.text
                font.pixelSize: Theme.heading
                font.weight: Font.DemiBold
                Layout.bottomMargin: Theme.gap
            }
            Repeater {
                model: sheet.mapping
                delegate: RowLayout {
                    id: row
                    required property var modelData
                    readonly property bool pressed: sheet.wheel.present && (modelData.compass !== undefined
                        ? modelData.compass.indexOf(dpad.compass) >= 0
                        : ((sheet.wheel.buttons >> modelData.bit) & 1) === 1)
                    Layout.fillWidth: true
                    Layout.preferredHeight: 32
                    spacing: Theme.gap * 2
                    Rectangle {
                        Layout.preferredWidth: 36; Layout.preferredHeight: 24
                        radius: Theme.radiusSmall
                        color: "transparent"
                        border.color: row.pressed ? Theme.accent : Theme.strokeStrong
                        border.width: Theme.hairline
                        Behavior on border.color { ColorAnimation { duration: Theme.fast } }
                        Text {
                            visible: row.modelData.chip !== undefined
                            anchors.centerIn: parent
                            text: row.modelData.chip || ""
                            color: row.pressed ? Theme.accent : Theme.textDim
                            font.pixelSize: Theme.label
                            font.features: { "tnum": 1 }
                        }
                        Icon {
                            visible: row.modelData.icon !== undefined
                            anchors.centerIn: parent
                            path: row.modelData.icon || ""
                            size: 16
                            strokeWidth: 1.5
                            color: row.pressed ? Theme.accent : Theme.textDim
                        }
                    }
                    Text {
                        Layout.fillWidth: true
                        text: sheet.txt["auth.map." + row.modelData.key]
                        color: row.pressed ? Theme.text : Theme.textDim
                        font.pixelSize: Theme.label
                        elide: Text.ElideRight
                    }
                }
            }
            AppButton {
                Layout.alignment: Qt.AlignRight
                Layout.topMargin: Theme.gap
                text: sheet.txt["action.close"]
                kind: "ghost"
                onClicked: sheet.close()
            }
        }
    }
}
