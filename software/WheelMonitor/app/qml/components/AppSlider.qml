import QtQuick
import QtQuick.Controls

// A thin track filled in `fill` (copper) up to the value, with a small knob.
Slider {
    id: control
    property color fill: Theme.accent
    implicitHeight: Theme.touch
    implicitWidth: 240
    leftPadding: 8
    rightPadding: 8

    background: Item {
        x: control.leftPadding
        y: control.topPadding + control.availableHeight / 2 - height / 2
        width: control.availableWidth
        height: 2
        Rectangle { anchors.fill: parent; radius: 1; color: Theme.strokeStrong }
        Rectangle {
            width: control.visualPosition * parent.width
            height: parent.height
            radius: 1
            color: control.fill
        }
    }
    handle: Item {
        x: control.leftPadding + control.visualPosition * control.availableWidth - width / 2
        y: control.topPadding + control.availableHeight / 2 - height / 2
        width: 32; height: 32
        Rectangle {
            anchors.fill: parent
            radius: width / 2
            color: control.pressed ? Theme.surfacePressed : control.hovered ? Theme.surfaceHigh : "transparent"
            border.color: control.visualFocus ? Theme.accent : "transparent"
            border.width: Theme.hairline
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        Rectangle {
            anchors.centerIn: parent
            width: 14; height: 14; radius: 7
            color: control.fill
        }
    }
}
