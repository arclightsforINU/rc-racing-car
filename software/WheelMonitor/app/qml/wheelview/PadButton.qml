import QtQuick
import "../components"

// One physical wheel button: a hairline outline with its number (and the wheel's own name for it, if
// any), washed faintly in copper while pressed, and the job it does on the car underneath. A button
// the car does not use says so in faint text.
Item {
    id: pad
    property int number
    property string tag
    property string job                 // empty: the car does not use this button
    property string unusedText
    property bool pressed: false
    property bool paddle: false
    property real bodyWidth: 50
    property real bodyHeight: 50

    readonly property int labelWidth: 100
    readonly property real wash: 0.14

    implicitWidth: Math.max(bodyWidth, labelWidth)
    implicitHeight: bodyHeight + Theme.gap + label.implicitHeight

    Rectangle {
        id: body
        x: (pad.width - width) / 2
        width: pad.bodyWidth
        height: pad.bodyHeight
        radius: pad.paddle ? Theme.radiusSmall : width / 2
        color: pad.pressed ? Theme.alpha(Theme.accent, pad.wash) : "transparent"
        border.color: pad.pressed ? Theme.accent : Theme.strokeStrong
        border.width: Theme.hairline
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Behavior on border.color { ColorAnimation { duration: Theme.fast } }

        Column {
            anchors.centerIn: parent
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: pad.number
                color: Theme.text
                font.pixelSize: Theme.heading
                font.weight: Font.Light
                font.features: { "tnum": 1 }
            }
            Text {
                visible: pad.tag !== ""
                anchors.horizontalCenter: parent.horizontalCenter
                text: pad.tag
                color: Theme.textFaint
                font.pixelSize: Theme.caption
            }
        }
    }
    Text {
        id: label
        anchors { top: body.bottom; topMargin: Theme.gap; horizontalCenter: parent.horizontalCenter }
        width: pad.labelWidth
        horizontalAlignment: Text.AlignHCenter
        text: pad.job !== "" ? pad.job : pad.unusedText
        color: pad.job === "" ? Theme.textFaint : pad.pressed ? Theme.text : Theme.textDim
        font.pixelSize: Theme.label
        elide: Text.ElideRight
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
}
