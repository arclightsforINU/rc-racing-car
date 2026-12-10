import QtQuick
import QtQuick.Controls

// A hairline capsule with a small knob; copper when on. The control keeps a 48 px touch target
// around the smaller visible shape.
AbstractButton {
    id: control
    checkable: true
    implicitWidth: Theme.touch
    implicitHeight: Theme.touch
    focusPolicy: Qt.StrongFocus

    readonly property color tone: checked ? Theme.accent : Theme.textDim

    Connections { target: control; function onToggled() { Feedback.toggle() } }

    background: Item {}
    contentItem: Item {
        Rectangle {
            id: track
            anchors.centerIn: parent
            width: 40; height: 22; radius: height / 2
            color: control.down ? Theme.surfacePressed : control.hovered ? Theme.surfaceHigh : "transparent"
            border.color: control.visualFocus ? Theme.accent : control.checked ? control.tone : Theme.strokeStrong
            border.width: Theme.hairline
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            Behavior on border.color { ColorAnimation { duration: Theme.normal } }
            Rectangle {
                width: 12; height: 12; radius: 6
                anchors.verticalCenter: parent.verticalCenter
                x: control.checked ? parent.width - width - 5 : 5
                color: control.tone
                Behavior on x { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
                Behavior on color { ColorAnimation { duration: Theme.normal } }
            }
        }
    }
}
