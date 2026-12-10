import QtQuick
import QtQuick.Layouts
import "../components"

// The warning-lamp row. Each lamp keeps its place but shows only while lit, so the row is empty on a quiet drive:
// lights and safety on the left, resources and status on the right, the turn arrows at the outer ends and the
// driving hint in the middle. Colours follow ISO 2575. During the lamp check every lamp is lit.
Item {
    id: bar
    property var car: ({})
    property bool lampCheck: false

    readonly property var txt: backend.strings
    readonly property bool batteryOn: car.batteryWarning === true || car.batteryStop === true
    readonly property bool timerOn: car.timeWarning === true || car.timeStop === true
    readonly property real lampSize: 30

    function lit(state) { return lampCheck || state === true }

    implicitHeight: 64

    Rectangle {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: Theme.hairline
        color: Theme.stroke
    }

    component Slot: Item {
        id: slot
        property alias path: tell.path
        property alias color: tell.color
        property bool on: false
        default property alias extra: slot.data
        implicitWidth: tell.implicitWidth
        implicitHeight: tell.implicitHeight
        opacity: on ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
        Telltale { id: tell; size: bar.lampSize; on: slot.on }
    }

    RowLayout {
        anchors { fill: parent; topMargin: Theme.hairline }
        spacing: Theme.gap

        Slot { path: Telltales.turnLeft; color: Theme.green; on: bar.lit(bar.car.left || bar.car.hazard) }
        Slot {
            path: Telltales.lowBeam; color: Theme.green
            on: bar.lit(bar.car.headlight && !bar.car.highBeam)
            Text {
                visible: bar.car.headlightMode === "auto"
                anchors { right: parent.right; bottom: parent.bottom; bottomMargin: 6 }
                text: "A"
                color: Theme.green
                font.pixelSize: Theme.caption
                font.weight: Theme.weightLabel
            }
        }
        Slot { path: Telltales.highBeam; color: Theme.blue; on: bar.lit(bar.car.highBeam) }
        Slot { path: Telltales.hazard; color: Theme.red; on: bar.lit(bar.car.hazard) }
        Slot { path: Telltales.brakeWarning; color: Theme.red; on: bar.lit(bar.car.emergencyBrake) }
        Slot { path: Telltales.signalLost; color: Theme.red; on: bar.lit(bar.car.signalLost) }

        Text {
            Layout.fillWidth: true
            Layout.leftMargin: Theme.margin
            Layout.rightMargin: Theme.margin
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            text: bar.car.hint ? bar.txt["hint." + bar.car.hint] : ""
            color: Theme.text
            font.pixelSize: Theme.body
        }

        Slot { path: Telltales.battery; color: bar.car.batteryStop ? Theme.red : Theme.amber; on: bar.lit(bar.batteryOn) }
        Slot { path: Telltales.timer; color: bar.car.timeStop ? Theme.red : Theme.amber; on: bar.lit(bar.timerOn) }
        Slot { path: Telltales.rearSonar; color: Theme.amber; on: bar.lit(bar.car.sensorFault) }
        Slot { path: Telltales.school; color: Theme.amber; on: bar.lit(bar.car.schoolZone) }
        Slot { path: Telltales.ignition; color: Theme.green; on: bar.lit(bar.car.ignition) }
        Slot { path: Telltales.turnRight; color: Theme.green; on: bar.lit(bar.car.right || bar.car.hazard) }
    }
}
