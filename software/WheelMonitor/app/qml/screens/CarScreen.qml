import QtQuick
import QtQuick.Layouts
import "../components"
import "../car"

// What state is the car in? The gear, the output and what holds it are the answer, large. The run
// time is the one fact beside it that always matters; lights, sensors, the trip and the LCD face are
// rows that show a single line and open in place, one at a time. Rows that do not apply are hidden.
// Wide windows put the hero and the rows side by side, narrow ones stack them; the page scrolls
// when the window is too short.
Item {
    id: page
    readonly property var car: backend.car
    readonly property int wideBreakpoint: 1000
    readonly property int columnGap: Theme.margin * 2
    readonly property int listMaxWidth: 560
    readonly property int contentMaxWidth: 1240
    property string openRow: ""

    function toggle(key) { openRow = openRow === key ? "" : key }

    Flickable {
        id: flick
        anchors.fill: parent
        contentWidth: width
        contentHeight: Math.max(height, content.implicitHeight + 2 * Theme.margin)
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        GridLayout {
            id: content
            width: Math.min(flick.width - 2 * Theme.margin, page.contentMaxWidth)
            x: (flick.width - width) / 2
            y: Theme.margin
            columns: page.width >= page.wideBreakpoint ? 2 : 1
            columnSpacing: page.columnGap
            rowSpacing: Theme.margin

            CarHero { Layout.fillWidth: true; Layout.alignment: Qt.AlignTop }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.maximumWidth: page.listMaxWidth
                Layout.alignment: Qt.AlignTop
                spacing: 0
                RunTimeBlock { Layout.fillWidth: true; Layout.bottomMargin: Theme.margin }
                Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
                LightsRow { Layout.fillWidth: true; visible: page.car.present; expanded: page.openRow === "lights"; flick: flick; onToggled: page.toggle("lights") }
                SensorsRow { Layout.fillWidth: true; expanded: page.openRow === "sensors"; flick: flick; onToggled: page.toggle("sensors") }
                TripRow { Layout.fillWidth: true; expanded: page.openRow === "trip"; flick: flick; onToggled: page.toggle("trip") }
                FaceRow { Layout.fillWidth: true; expanded: page.openRow === "face"; flick: flick; onToggled: page.toggle("face") }
            }
        }
    }
}
