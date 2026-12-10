import QtQuick
import QtQuick.Controls

// Always visible while there is something to scroll: the cockpit is used by touch, where a bar
// that fades out hides that the page continues.
ScrollBar {
    id: bar
    implicitWidth: 10
    padding: 4
    contentItem: Rectangle {
        implicitWidth: 2
        color: bar.pressed ? Theme.textDim : bar.hovered ? Theme.textFaint : Theme.strokeStrong
        opacity: bar.size < 1 ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
}
