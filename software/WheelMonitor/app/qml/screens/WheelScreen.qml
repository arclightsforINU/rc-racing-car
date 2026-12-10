import QtQuick
import QtQuick.Layouts
import "../components"
import "../wheelview"

// Is the wheel working? The wheel turning, the steering and the pedals are the answer, large. Which
// buttons are held, the device and what the car receives are rows that show a single line and open
// in place, one at a time. A problem with the wheel, or a session that may not drive, is said above
// them, because it changes what the rest means.
Item {
    id: page
    readonly property var txt: backend.strings
    readonly property var wheel: backend.wheel
    readonly property int contentMaxWidth: 1240
    // The wheel drawing grows with the window height, within these bounds.
    readonly property int heroMinSize: 280
    readonly property int heroMaxSize: 420
    readonly property real heroHeightShare: 0.42
    readonly property int footerHeight: Theme.touch
    property string openRow: ""

    function toggle(key) { openRow = openRow === key ? "" : key }

    Flickable {
        id: flick
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: page.height - page.footerHeight
        contentWidth: width
        contentHeight: content.implicitHeight + 2 * Theme.margin
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        ColumnLayout {
            id: content
            width: Math.min(flick.width - 2 * Theme.margin, page.contentMaxWidth)
            x: (flick.width - width) / 2
            y: Theme.margin
            spacing: Theme.margin

            // The hero and the rows span the whole column, as on the Car screen, so the page has one right edge.
            WheelHero { Layout.fillWidth: true; size: Math.max(page.heroMinSize, Math.min(page.heroMaxSize, page.height * page.heroHeightShare)) }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: Theme.margin
                Notice {
                    visible: page.wheel.problem !== ""
                    Layout.fillWidth: true
                    title: txt["wheel.device.problem"]
                    text: page.wheel.problem
                }
                Notice {
                    visible: backend.link.running && !backend.session.mayDrive
                    Layout.fillWidth: true
                    title: txt["auth.viewOnly"]
                    text: txt["wheel.car.neutral"]
                }
                ColumnLayout {
                    id: rows
                    Layout.fillWidth: true
                    spacing: 0
                    Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
                    ButtonsRow { Layout.fillWidth: true; expanded: page.openRow === "buttons"; flick: flick; onToggled: page.toggle("buttons") }
                    DeviceRow { Layout.fillWidth: true; expanded: page.openRow === "device"; flick: flick; onToggled: page.toggle("device") }
                    SentRow { Layout.fillWidth: true; expanded: page.openRow === "sent"; flick: flick; onToggled: page.toggle("sent") }
                }
            }
        }
    }

    RowLayout {
        id: footer
        width: Math.min(page.width - 2 * Theme.margin, page.contentMaxWidth)
        x: (page.width - width) / 2
        anchors.bottom: parent.bottom
        height: page.footerHeight
        spacing: Theme.gap * 1.5
        Rectangle {
            Layout.preferredWidth: 24; Layout.preferredHeight: 24
            Layout.alignment: Qt.AlignVCenter
            radius: Theme.radiusSmall
            color: "transparent"
            border.color: Theme.strokeStrong
            border.width: Theme.hairline
            Text { anchors.centerIn: parent; text: "7"; color: Theme.textDim; font.pixelSize: Theme.label }
        }
        Text { text: txt["wheel.hint.back"]; color: Theme.textFaint; font.pixelSize: Theme.label; Layout.alignment: Qt.AlignVCenter }
        Item { Layout.fillWidth: true }
    }
}
