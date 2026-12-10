import QtQuick
import "../components"

// The D-pad as eight directions. `dpad` is what the wheel reports: hundredths of a degree
// clockwise from up, 0xFFFF when released.
Item {
    id: compass
    property var dpad: null
    property string jobText          // what the lit direction does on the car; empty when it does nothing
    property string centreText
    property bool present: false

    readonly property int released: 0xFFFF
    readonly property int directions: 8
    readonly property real degrees: dpad === null || dpad === undefined || dpad === released ? NaN : dpad / 100
    readonly property int lit: isNaN(degrees) ? -1 : Math.round(degrees / (360 / directions)) % directions
    readonly property real arrowRadius: width * 0.36
    readonly property real wash: 0.14

    implicitWidth: 170
    implicitHeight: 170
    opacity: present ? 1 : 0.5

    Rectangle {
        anchors.fill: parent
        radius: width / 2
        color: "transparent"
        border.color: Theme.strokeStrong
        border.width: Theme.hairline
    }
    Repeater {
        model: compass.directions
        delegate: Item {
            id: arrow
            required property int index
            readonly property bool on: index === compass.lit
            x: compass.width / 2
            y: compass.height / 2
            rotation: index * (360 / compass.directions)
            Rectangle {
                x: -width / 2
                y: -compass.arrowRadius - height / 2
                width: 32; height: 32
                radius: 16
                color: arrow.on ? Theme.alpha(Theme.accent, compass.wash) : "transparent"
                Behavior on color { ColorAnimation { duration: Theme.fast } }
                Chevron {
                    anchors.centerIn: parent
                    rotation: 180
                    size: arrow.index % 2 === 0 ? 20 : 14
                    color: arrow.on ? Theme.accent : Theme.textFaint
                }
            }
        }
    }
    Column {
        anchors.centerIn: parent
        spacing: 1
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: !compass.present ? Fmt.none : isNaN(compass.degrees) ? compass.centreText : Fmt.num(compass.degrees, 1) + "\u00B0"
            color: compass.present && !isNaN(compass.degrees) ? Theme.text : Theme.textFaint
            font.pixelSize: Theme.body
            font.features: { "tnum": 1 }
        }
        Text {
            visible: compass.jobText !== ""
            anchors.horizontalCenter: parent.horizontalCenter
            text: compass.jobText
            color: Theme.accent
            font.pixelSize: Theme.caption
        }
    }
}
