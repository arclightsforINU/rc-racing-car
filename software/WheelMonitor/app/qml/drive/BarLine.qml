import QtQuick
import QtQuick.Layouts
import "../components"

// One reading as a thin line filled from the left, its label at the left and its value at the right, as the Car
// screen draws the output: the pedals under the power gauge, the rear distance and the link under the run-time
// meter. A reading that is not known shows an empty line and dashes, never 0.
RowLayout {
    id: line
    property string label
    property var pct: null                  // how full the line is, 0..100
    property string value: Fmt.none
    property string unit
    property color tone: Theme.accent       // the filled part
    property color valueColor: Theme.text

    spacing: Theme.gap * 2

    Caption { text: line.label; Layout.preferredWidth: 72 }
    LevelBar {
        Layout.fillWidth: true
        Layout.alignment: Qt.AlignVCenter
        fraction: line.pct === null || line.pct === undefined ? 0 : line.pct / 100
        tone: line.tone
    }
    Readout {
        value: line.value
        unit: line.unit
        color: line.valueColor
        size: Theme.body
        weight: Font.Normal
        align: Text.AlignRight
        Layout.preferredWidth: 56
        Layout.preferredHeight: implicitHeight
    }
}
