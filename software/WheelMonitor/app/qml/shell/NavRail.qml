import QtQuick
import "../components"
import "../diagnostics"

// The left rail: the wordmark, one item per page, and the signed-in user at the bottom. The
// current page is marked only by TwoLines at the rail's edge, which slides between items.
Item {
    id: rail
    property var pages: []
    property int current: 0
    signal selected(int index)
    readonly property var txt: backend.strings
    readonly property int itemHeight: 60

    width: Theme.railWidth
    Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: Theme.hairline; color: Theme.stroke }

    Text {
        id: mark
        // Centred on the status bar's line so the mark and the clock share one baseline row.
        anchors { verticalCenter: parent.top; verticalCenterOffset: Theme.statusBarHeight / 2; horizontalCenter: parent.horizontalCenter }
        // Trailing letter spacing would push the mark off centre; offset by half of it.
        anchors.horizontalCenterOffset: font.letterSpacing / 2
        text: "RC"
        color: Theme.text
        font.pixelSize: Theme.heading
        font.weight: Theme.weightDisplay
        font.letterSpacing: 3
    }

    Column {
        id: items
        anchors { top: parent.top; topMargin: 72; left: parent.left; right: parent.right }

        Repeater {
            id: repeater
            model: rail.pages
            delegate: Item {
                id: item
                required property var modelData
                required property int index
                readonly property bool chosen: index === rail.current
                readonly property color tone: chosen || hover.hovered ? Theme.text : Theme.textDim
                width: rail.width
                height: rail.itemHeight

                Rectangle {
                    anchors { fill: parent; leftMargin: 14; rightMargin: 14; topMargin: 4; bottomMargin: 4 }
                    radius: Theme.radiusSmall
                    color: tap.pressed ? Theme.surfacePressed : hover.hovered && !item.chosen ? Theme.surfaceHigh : "transparent"
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                Icon {
                    id: glyph
                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 10 }
                    path: item.modelData.icon
                    size: 22
                    color: item.tone
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                // How many self-check rows need a look; coloured text, as DESIGN.md rule 7 asks of status.
                Text {
                    visible: item.modelData.key === "diagnostics" && Health.problems.length > 0
                    anchors { left: glyph.right; leftMargin: 3; top: glyph.top; topMargin: -2 }
                    text: Health.problems.length
                    color: Health.faults > 0 ? Theme.red : Theme.amber
                    font.pixelSize: Theme.caption
                    font.weight: Theme.weightLabel
                    font.features: { "tnum": 1 }
                }
                Text {
                    anchors { horizontalCenter: parent.horizontalCenter; top: glyph.bottom; topMargin: 6 }
                    text: rail.txt["nav." + item.modelData.key] || ""
                    color: item.chosen || hover.hovered ? Theme.text : Theme.textFaint
                    font.pixelSize: Theme.caption
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
                TapHandler {
                    id: tap
                    onTapped: rail.selected(item.index)
                }
            }
        }
    }

    TwoLines {
        vertical: true
        visible: rail.current >= 0 && rail.current < rail.pages.length
        x: 0
        y: items.y + rail.current * rail.itemHeight + 14
        height: rail.itemHeight - 28
        Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
    }

    Column {
        anchors { bottom: parent.bottom; bottomMargin: 20; horizontalCenter: parent.horizontalCenter }
        spacing: Theme.gap
        Avatar {
            anchors.horizontalCenter: parent.horizontalCenter
            size: 36
            guest: backend.session.guest === true
            name: backend.session.user ? backend.session.user.name : ""
            colorIndex: backend.session.user ? backend.session.user.color : 0
            TapHandler { onTapped: profileMenu.open() }
            HoverHandler { cursorShape: Qt.PointingHandCursor }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            width: Theme.railWidth - 16
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            text: backend.session.user ? backend.session.user.name : rail.txt["auth.guest"] || ""
            color: Theme.textFaint
            font.pixelSize: Theme.caption
        }
    }

    ProfileMenu { id: profileMenu; x: Theme.railWidth + 8; y: rail.height - height - 16 }
}
