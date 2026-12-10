import QtQuick

// The brand's signature mark: two parallel hairlines in copper. It marks what is active (nav item,
// selected segment) and the one key divider of a hero screen; see DESIGN.md rule 4.
Item {
    id: lines
    property color color: Theme.accent
    property bool vertical: false
    implicitWidth: vertical ? 2 * Theme.hairline + Theme.lineGap : 40
    implicitHeight: vertical ? 40 : 2 * Theme.hairline + Theme.lineGap

    Rectangle {
        color: lines.color
        width: lines.vertical ? Theme.hairline : lines.width
        height: lines.vertical ? lines.height : Theme.hairline
    }
    Rectangle {
        color: lines.color
        x: lines.vertical ? Theme.hairline + Theme.lineGap : 0
        y: lines.vertical ? 0 : Theme.hairline + Theme.lineGap
        width: lines.vertical ? Theme.hairline : lines.width
        height: lines.vertical ? lines.height : Theme.hairline
    }
}
