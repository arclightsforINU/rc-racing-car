import QtQuick

// A labelled value with its unit; numbers use tabular figures so they do not jitter as they change.
// `widest` names the widest value it shows: its width is kept, the number set flush against the unit, so a
// value with fewer digits does not shrink the readout and move what is laid out beside it. The unit keeps
// its place while there is no value for the same reason.
Item {
    id: readout
    property string label: ""
    property string value: Fmt.none
    property string unit: ""
    property real size: 34
    property color color: Theme.text
    property int align: Text.AlignLeft
    property int weight: Theme.weightDisplay
    property string widest: ""

    readonly property real numberWidth: Math.max(number.implicitWidth, widestInk.advanceWidth)
    implicitWidth: Math.max(caption.implicitWidth, numberWidth + (unitText.visible ? unitText.implicitWidth + 6 : 0))

    TextMetrics { id: widestInk; font: number.font; text: readout.widest }
    implicitHeight: (label ? caption.implicitHeight + 6 : 0) + number.implicitHeight

    Text {
        id: caption
        visible: readout.label !== ""
        text: readout.label
        color: Theme.textFaint
        font.pixelSize: Theme.label
        font.weight: Theme.weightLabel
        font.letterSpacing: Theme.labelSpacing
        font.capitalization: Font.AllUppercase
        anchors.left: readout.align === Text.AlignLeft ? parent.left : undefined
        anchors.horizontalCenter: readout.align === Text.AlignHCenter ? parent.horizontalCenter : undefined
        anchors.right: readout.align === Text.AlignRight ? parent.right : undefined
    }
    Row {
        anchors.top: readout.label ? caption.bottom : parent.top
        anchors.topMargin: readout.label ? 6 : 0
        anchors.left: readout.align === Text.AlignLeft ? parent.left : undefined
        anchors.horizontalCenter: readout.align === Text.AlignHCenter ? parent.horizontalCenter : undefined
        anchors.right: readout.align === Text.AlignRight ? parent.right : undefined
        spacing: 6
        Text {
            id: number
            width: readout.numberWidth
            horizontalAlignment: Text.AlignRight
            text: readout.value
            color: readout.value === Fmt.none ? Theme.textFaint : readout.color
            font.pixelSize: readout.size
            font.weight: readout.weight
            font.features: { "tnum": 1 }
        }
        Text {
            id: unitText
            visible: readout.unit !== ""
            opacity: readout.value === Fmt.none ? 0 : 1
            text: readout.unit
            color: Theme.textDim
            font.pixelSize: Math.max(Theme.label, Math.round(readout.size * 0.32))
            font.weight: Font.Normal
            anchors.baseline: number.baseline
        }
    }
}
