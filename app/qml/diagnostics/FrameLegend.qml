import QtQuick
import "../components"

// The colour of each kind of byte group.
Row {
    spacing: Theme.gap * 3
    Repeater {
        model: DiagColors.kindOrder
        delegate: Row {
            required property string modelData
            spacing: 6
            Rectangle {
                width: 6; height: 6; radius: 3
                color: DiagColors.kinds[modelData]
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                text: backend.strings["diag.kind." + modelData]
                color: Theme.textDim
                font.pixelSize: Theme.caption
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }
}
