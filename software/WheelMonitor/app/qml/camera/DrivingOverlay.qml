import QtQuick
import "../components"

// What the driver needs on top of the picture: the gear with one value, distances only when they
// matter (the rear one large in R, either one when close), the recording or replay mark, and the
// lamps that are on. Light type on a faint scrim at the edges, so it reads on any picture and in
// both themes; nothing else is drawn.
Item {
    id: overlay
    property var car: ({})
    property var cam: ({})
    readonly property var txt: backend.strings

    readonly property bool present: car.present === true
    readonly property bool reverse: car.gear === "R"
    readonly property color ink: "#FFFFFF"
    readonly property color inkDim: "#B8FFFFFF"
    readonly property int edge: 32

    // The car reports speed only with a speed sensor; the output is always there.
    readonly property bool hasSpeed: present && car.speedCmS !== null && car.speedCmS !== undefined
    readonly property string valueText: !present ? Fmt.none
        : hasSpeed ? Fmt.num(car.speedCmS) : Fmt.num(Math.abs(car.output))
    readonly property string valueUnit: !present ? "" : txt[hasSpeed ? "unit.cmS" : "unit.pct"]
    readonly property string valueLabel: txt[hasSpeed ? "drive.speed" : "drive.power"]

    readonly property bool rearShown: present && !reverse && Zones.isClose(car.rearCm)
    readonly property bool frontShown: present && Zones.isClose(car.frontCm)
    readonly property bool lampsOn: car.emergencyBrake === true || car.timeWarning === true || car.timeStop === true

    Rectangle {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: 150
        gradient: Gradient {
            GradientStop { position: 0; color: "#8C000000" }
            GradientStop { position: 1; color: "#00000000" }
        }
    }
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: overlay.reverse ? 260 : 150
        Behavior on height { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
        gradient: Gradient {
            GradientStop { position: 0; color: "#00000000" }
            GradientStop { position: 1; color: "#8C000000" }
        }
    }

    // gear and one value
    Row {
        anchors { left: parent.left; top: parent.top; leftMargin: overlay.edge; topMargin: overlay.edge - 8 }
        spacing: 20
        Text {
            id: gear
            text: overlay.present && car.gear !== "" ? car.gear : Fmt.none
            color: overlay.present && car.gear !== "" ? overlay.ink : Qt.rgba(1, 1, 1, 0.4)
            font.pixelSize: Theme.display
            font.weight: Theme.weightDisplay
        }
        Column {
            anchors.verticalCenter: gear.verticalCenter
            Text {
                text: overlay.valueLabel
                color: overlay.inkDim
                font.pixelSize: Theme.label
                font.weight: Theme.weightLabel
                font.letterSpacing: Theme.labelSpacing
                font.capitalization: Font.AllUppercase
            }
            Row {
                spacing: 6
                Text {
                    id: value
                    text: overlay.valueText
                    color: overlay.valueText === Fmt.none ? Qt.rgba(1, 1, 1, 0.4) : overlay.ink
                    font.pixelSize: Theme.title
                    font.weight: Theme.weightDisplay
                    font.features: { "tnum": 1 }
                }
                Text {
                    anchors.baseline: value.baseline
                    text: overlay.valueUnit
                    color: overlay.inkDim
                    font.pixelSize: Theme.body
                }
            }
        }
    }

    // recording / replay mark
    Row {
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: overlay.edge }
        spacing: 8
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: 8; height: 8; radius: 4
            color: cam.state === "replay" ? Theme.amber : Theme.red
        }
        Text {
            text: cam.state === "replay" ? txt["camera.replay"] : txt["camera.rec"]
            color: overlay.ink
            font.pixelSize: Theme.label
            font.weight: Theme.weightLabel
            font.letterSpacing: Theme.labelSpacing
            font.capitalization: Font.AllUppercase
        }
        visible: cam.state === "replay" || (cam.state === "live" && cam.recording === true)
    }

    // lamps that are on
    Row {
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: overlay.edge - 6; bottomMargin: overlay.edge - 6 }
        visible: overlay.lampsOn
        Telltale { path: Telltales.brakeWarning; color: Theme.red; on: car.emergencyBrake === true; visible: on }
        Telltale {
            path: Telltales.timer
            color: car.timeStop === true ? Theme.red : Theme.amber
            on: car.timeWarning === true || car.timeStop === true
            visible: on
        }
    }

    // the park-assist distance: the camera looks forward, so in R this is how the rear is seen
    Column {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: overlay.edge }
        opacity: overlay.reverse ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        spacing: 0
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: overlay.txt["drive.rear"]
            color: overlay.inkDim
            font.pixelSize: Theme.label
            font.weight: Theme.weightLabel
            font.letterSpacing: Theme.labelSpacing
            font.capitalization: Font.AllUppercase
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10
            Text {
                id: rearNumber
                text: Fmt.num(overlay.present ? car.rearCm : null)
                color: text === Fmt.none ? Qt.rgba(1, 1, 1, 0.4) : Zones.color(car.rearCm, Theme.text)
                font.pixelSize: Theme.displayXL
                font.weight: Theme.weightDisplay
                font.features: { "tnum": 1 }
            }
            Text {
                visible: rearNumber.text !== Fmt.none
                anchors.baseline: rearNumber.baseline
                text: overlay.txt["unit.cm"]
                color: overlay.inkDim
                font.pixelSize: Theme.title
            }
        }
    }

    // either distance, small, when it is close
    Row {
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: overlay.edge; bottomMargin: overlay.edge }
        spacing: 32
        visible: !overlay.reverse
        Repeater {
            model: [
                { key: "drive.front", shown: overlay.frontShown, cm: car.frontCm },
                { key: "drive.rear", shown: overlay.rearShown, cm: car.rearCm }
            ]
            delegate: Column {
                required property var modelData
                visible: modelData.shown
                Text {
                    text: overlay.txt[modelData.key]
                    color: overlay.inkDim
                    font.pixelSize: Theme.label
                    font.weight: Theme.weightLabel
                    font.letterSpacing: Theme.labelSpacing
                    font.capitalization: Font.AllUppercase
                }
                Row {
                    spacing: 6
                    Text {
                        id: near
                        text: Fmt.num(modelData.cm)
                        color: Zones.color(modelData.cm, Theme.text)
                        font.pixelSize: Theme.display * 0.6
                        font.weight: Theme.weightDisplay
                        font.features: { "tnum": 1 }
                    }
                    Text {
                        anchors.baseline: near.baseline
                        text: overlay.txt["unit.cm"]
                        color: overlay.inkDim
                        font.pixelSize: Theme.body
                    }
                }
            }
        }
    }
}
