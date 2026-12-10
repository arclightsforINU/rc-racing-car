import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// A scrolling column of sections. The Flickable reaches the edges of the screen; the content sits
// inside its margins, `gutter` being the space to whatever stands at its left.
Flickable {
    id: page
    default property alias content: column.data
    property real maxContentWidth: 100000
    property real gutter: Theme.margin * 1.5
    property real spacing: Theme.gap * 5

    clip: true
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick
    topMargin: Theme.margin
    bottomMargin: Theme.margin
    leftMargin: gutter
    rightMargin: Theme.margin
    contentWidth: column.width
    contentHeight: column.implicitHeight
    ScrollBar.vertical: SlimScrollBar {}

    ColumnLayout {
        id: column
        width: Math.min(page.width - page.leftMargin - page.rightMargin, page.maxContentWidth)
        spacing: page.spacing
    }
}
