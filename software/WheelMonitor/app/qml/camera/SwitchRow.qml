import QtQuick
import QtQuick.Layouts
import "../components"

// A label and a switch. The switch shows what the camera reports (`current`), so a refused
// change turns back instead of pretending it worked.
RowLayout {
    id: row
    property string label: ""
    property var current: null      // null: not reported yet
    signal toggled(bool checked)

    spacing: Theme.gap

    Text {
        Layout.fillWidth: true
        text: row.label
        color: Theme.textDim
        font.pixelSize: Theme.body
        elide: Text.ElideRight
    }
    AppSwitch {
        id: toggle
        checked: row.current === true
        onToggled: {
            row.toggled(checked)
            checked = Qt.binding(() => row.current === true)
        }
    }
}
