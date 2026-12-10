import QtQuick
import QtQuick.Layouts
import "../components"

// One row of the controls list: name, the visual (the children), and the raw value.
Item {
    id: line
    property string label
    property string value
    property bool active: false
    default property alias visual: slot.data

    readonly property int labelWidth: 100
    readonly property int valueWidth: 90

    implicitHeight: 40

    RowLayout {
        anchors.fill: parent
        spacing: Theme.gap * 3
        Caption { text: line.label; Layout.preferredWidth: line.labelWidth; Layout.alignment: Qt.AlignVCenter }
        Item { id: slot; Layout.fillWidth: true; Layout.fillHeight: true }
        Text {
            visible: line.value !== ""
            text: line.value
            color: line.active ? Theme.text : Theme.textFaint
            font.family: Theme.mono
            font.pixelSize: Theme.label + 1
            horizontalAlignment: Text.AlignRight
            Layout.preferredWidth: line.valueWidth
            Layout.alignment: Qt.AlignVCenter
        }
    }
}
