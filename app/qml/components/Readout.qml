import QtQuick

// A labelled value with its unit; numbers use tabular figures so they do not jitter as they change.
Item {
    id: readout
    property string label: ""
    property string value: Fmt.none
    property string unit: ""
    property real size: 34
    property color color: Theme.text
    property int align: Text.AlignLeft
    property int weight: Theme.weightDisplay

    implicitWidth: Math.max(caption.implicitWidth, number.implicitWidth + (unitText.visible ? unitText.implicitWidth + 6 : 0))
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
            text: readout.value
            color: readout.value === Fmt.none ? Theme.textFaint : readout.color
            font.pixelSize: readout.size
            font.weight: readout.weight
            font.features: { "tnum": 1 }
        }
        Text {
            id: unitText
            visible: readout.unit !== "" && readout.value !== Fmt.none
            text: readout.unit
            color: Theme.textDim
            font.pixelSize: Math.max(Theme.label, Math.round(readout.size * 0.32))
            font.weight: Font.Normal
            anchors.baseline: number.baseline
        }
    }
}
