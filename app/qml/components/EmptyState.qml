import QtQuick
import QtQuick.Layouts

// A message that stands in for missing content: nothing recorded yet, a device that does not
// answer, a picture that is not there. The block is centred in the area it fills, every line
// centred in it. Children are the actions (buttons, a help block) and sit below the text as one
// block: a single child is centred by its own width; give several the same width or set
// Layout.alignment on each.
//
// Give it an area (anchors.fill) to centre in that area, or place it with anchors.centerIn to
// let it shrink to its text.
Item {
    id: state
    property string iconPath: ""
    property string title: ""
    property string body: ""
    default property alias actions: actionSlot.data
    readonly property int maxWidth: 480

    implicitWidth: Math.min(maxWidth, column.implicitWidth)
    implicitHeight: column.implicitHeight

    ColumnLayout {
        id: column
        anchors.centerIn: parent
        width: Math.min(state.maxWidth, state.width)
        spacing: Theme.gap

        Icon {
            visible: state.iconPath !== ""
            Layout.alignment: Qt.AlignHCenter
            Layout.bottomMargin: Theme.gap
            path: state.iconPath
            size: 32
            color: Theme.textDim
        }
        Text {
            visible: text !== ""
            Layout.fillWidth: true
            text: state.title
            color: Theme.text
            font.pixelSize: Theme.heading
            font.weight: Font.Light
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }
        Text {
            visible: text !== ""
            Layout.fillWidth: true
            text: state.body
            color: Theme.textDim
            font.pixelSize: Theme.body
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }
        ColumnLayout {
            id: actionSlot
            visible: implicitHeight > 0
            Layout.alignment: Qt.AlignHCenter
            Layout.fillWidth: false
            Layout.maximumWidth: state.maxWidth
            Layout.topMargin: Theme.gap * 2
            spacing: Theme.gap * 2
        }
    }
}
