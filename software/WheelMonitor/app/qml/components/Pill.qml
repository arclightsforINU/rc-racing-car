import QtQuick

// A quiet status tag: text in `tone`, led by its icon or, without one, a 6 px dot (DESIGN.md rule 7).
// `solid` adds a hairline frame for the rare tag that must stand apart from text around it; it is
// never a filled capsule.
Item {
    id: pill
    property string text
    property color tone: Theme.textDim
    property string iconPath: ""
    property bool solid: false
    property bool dot: true

    readonly property real inset: solid ? 10 : 0

    implicitHeight: 28
    implicitWidth: row.implicitWidth + 2 * inset

    Rectangle {
        visible: pill.solid
        anchors.fill: parent
        radius: Theme.radiusSmall
        color: "transparent"
        border.color: Theme.alpha(pill.tone, 0.45)
        border.width: Theme.hairline
    }
    Row {
        id: row
        x: pill.inset
        anchors.verticalCenter: parent.verticalCenter
        spacing: Theme.gap
        Icon {
            visible: pill.iconPath !== ""
            path: pill.iconPath
            size: 16
            color: pill.tone
            anchors.verticalCenter: parent.verticalCenter
        }
        Rectangle {
            visible: pill.iconPath === "" && pill.dot
            width: 6; height: 6; radius: 3
            color: pill.tone
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: pill.text
            color: pill.tone
            font.pixelSize: Theme.label
            font.weight: Theme.weightLabel
            font.features: { "tnum": 1 }
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
