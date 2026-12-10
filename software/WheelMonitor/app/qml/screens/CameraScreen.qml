import QtQuick
import "../components"
import "../camera"

// The camera's picture, full size, with the few driving facts over it. Settings open on demand.
Item {
    id: screen
    readonly property var txt: backend.strings
    readonly property var cam: backend.camera
    readonly property bool showing: cam.state === "live" || cam.state === "replay"
    readonly property string imageKind: cam.state === "replay" ? "replay" : "live"

    Rectangle {
        anchors.fill: parent
        color: screen.showing ? "#000000" : "transparent"
        Behavior on color { ColorAnimation { duration: Theme.normal } }
    }
    // The picture keeps the camera's proportions, centred on the black stage; the overlay sits on the picture.
    Item {
        id: picture
        readonly property real aspect: screen.cam.width && screen.cam.height ? screen.cam.width / screen.cam.height : 4 / 3
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height * aspect)
        height: width / aspect

        FrameImage {
            anchors.fill: parent
            source: screen.showing && screen.cam.frame > 0 ? "image://camera/" + screen.imageKind + "/" + screen.cam.frame : ""
        }
        DrivingOverlay {
            anchors.fill: parent
            car: backend.car
            cam: screen.cam
            opacity: screen.showing ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        }
    }

    StateCard {
        anchors.centerIn: parent
        // Moves aside for the settings panel so neither covers the other.
        anchors.horizontalCenterOffset: panel.open ? -(panel.width + Theme.gap * 2) / 2 : 0
        Behavior on anchors.horizontalCenterOffset { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
        cam: screen.cam
        opacity: screen.showing ? 0 : 1
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
    }

    Row {
        anchors { right: parent.right; top: parent.top; rightMargin: Theme.margin - 12; topMargin: Theme.margin - 12 }
        opacity: panel.open ? 0 : 1
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
        IconButton {
            visible: screen.showing
            iconPath: Icons.camera
            tint: screen.showing ? "#FFFFFF" : Theme.textDim
            onClicked: {
                var result = backend.takePhoto()
                if (result.ok) app.toast("info", screen.txt["camera.photo.saved"] + ": " + result.name)
                else app.toast("error", screen.txt["camera.photo.failed"] + ": " + result.error)
            }
        }
        IconButton {
            iconPath: Icons.slidersHorizontal
            tint: screen.showing ? "#FFFFFF" : Theme.textDim
            onClicked: panel.open = true
        }
    }

    ControlPanel {
        id: panel
        objectName: "cameraPanel"
        property bool open: false
        cam: screen.cam
        y: Theme.gap * 2
        x: open ? screen.width - width - Theme.gap * 2 : screen.width + 48
        visible: x < screen.width
        Behavior on x { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
        onCloseRequested: open = false
    }
}
