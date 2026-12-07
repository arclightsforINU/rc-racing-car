import QtQuick
import QtQuick.Layouts

// A row that shows one fact and opens to the rest in place: the way a screen keeps detail one tap
// away instead of listing it. The owner decides which row is open (`expanded`) and flips it on
// `toggled`, so a page can keep a single row open. Put a hairline above the first row; every row
// draws the one below it. With `flick` set, an opened row is scrolled into view.
Item {
    id: row
    property string label
    property string summary
    property color summaryColor: Theme.textDim
    property bool expanded: false
    property Flickable flick: null
    // The opened content, a single item. It exists only while the row is open, so a closed row
    // costs nothing however fast its data changes.
    default property Component content
    signal toggled()

    readonly property int headHeight: Theme.touch + Theme.gap
    readonly property int bodyInset: Theme.gap * 2
    readonly property int chevronSize: 14
    property real reveal: expanded ? 1 : 0
    Behavior on reveal { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }

    implicitWidth: 320
    implicitHeight: headHeight + (opened.implicitHeight + 2 * bodyInset) * reveal + Theme.hairline

    onExpandedChanged: if (expanded && flick) scrollIntoView.restart()
    Timer {
        id: scrollIntoView
        interval: Theme.normal + 40
        onTriggered: {
            // Only as far as needed for the whole row to show; never back up.
            const bottom = row.mapToItem(row.flick.contentItem, 0, row.height).y + Theme.margin
            const limit = Math.max(0, row.flick.contentHeight - row.flick.height)
            scroll.to = Math.min(limit, Math.max(row.flick.contentY, bottom - row.flick.height))
            scroll.restart()
        }
    }
    NumberAnimation { id: scroll; target: row.flick; property: "contentY"; duration: Theme.normal; easing.type: Easing.InOutCubic }

    Rectangle {
        width: parent.width
        height: row.headHeight
        color: press.pressed ? Theme.surfacePressed : hover.hovered ? Theme.surfaceHigh : "transparent"
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
    RowLayout {
        width: parent.width
        height: row.headHeight
        spacing: Theme.gap * 2
        Text {
            text: row.label
            color: Theme.text
            font.pixelSize: Theme.body
            Layout.preferredWidth: implicitWidth
        }
        Text {
            text: row.summary
            color: row.summaryColor
            font.pixelSize: Theme.body
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignRight
            Layout.fillWidth: true
        }
        Chevron {
            Layout.preferredWidth: row.chevronSize
            Layout.preferredHeight: row.chevronSize
            size: row.chevronSize
            rotation: 180 * row.reveal
        }
    }
    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler {
        id: press
        onTapped: {
            if (row.expanded) Feedback.close(); else Feedback.open()
            row.toggled()
        }
    }

    Item {
        y: row.headHeight
        width: parent.width
        height: (opened.implicitHeight + 2 * row.bodyInset) * row.reveal
        clip: true
        opacity: row.reveal
        Loader {
            id: opened
            y: row.bodyInset
            width: parent.width
            active: row.reveal > 0
            sourceComponent: row.content
        }
    }
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: Theme.hairline
        color: Theme.stroke
    }
}
