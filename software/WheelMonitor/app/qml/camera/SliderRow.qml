import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// A label, a slider and its value on one line. `current` is what the camera reports; the slider
// follows it except while it is being dragged, and every move is reported through `committed`.
RowLayout {
    id: row
    property string label: ""
    property var current: null      // null: not reported yet
    property real from: 0
    property real to: 100
    property real stepSize: 1
    property string valueText: Fmt.none
    signal committed(real value)

    spacing: Theme.gap

    Text {
        Layout.preferredWidth: 80
        text: row.label
        color: Theme.textDim
        font.pixelSize: Theme.body
        elide: Text.ElideRight
    }
    AppSlider {
        id: slider
        Layout.fillWidth: true
        from: row.from
        to: row.to
        stepSize: row.stepSize
        snapMode: Slider.SnapAlways
        onMoved: row.committed(value)
    }
    Binding {
        target: slider
        property: "value"
        value: row.current === null || row.current === undefined ? row.from : row.current
        when: !slider.pressed
    }
    Text {
        Layout.preferredWidth: 48
        horizontalAlignment: Text.AlignRight
        text: row.valueText
        color: row.valueText === Fmt.none ? Theme.textFaint : Theme.text
        font.pixelSize: Theme.body
        font.features: { "tnum": 1 }
    }
}
