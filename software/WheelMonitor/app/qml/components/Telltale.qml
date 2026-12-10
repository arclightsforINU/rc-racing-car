import QtQuick

// One telltale (a Telltales symbol): flat, lit in its ISO 2575 colour when on, very faint when off.
Item {
    id: tell
    property string path
    property bool on: false
    property color color: Theme.green
    property real size: 34

    implicitWidth: size + 12
    implicitHeight: size + 12

    Icon {
        anchors.centerIn: parent
        path: tell.path
        size: tell.size
        filled: true
        color: tell.on ? tell.color : Theme.off
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
}
