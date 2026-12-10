import QtQuick

// Mutually exclusive options as plain text; the chosen one is in Theme.text with TwoLines under
// it, and the lines slide to a new choice. options: [{ value, label }].
Item {
    id: seg
    property var options: []
    property var value
    signal activated(var value)

    readonly property int chosenIndex: options.findIndex(o => o.value === value)
    readonly property int inset: 14

    implicitHeight: Theme.touch
    implicitWidth: row.implicitWidth

    Row {
        id: row
        height: parent.height
        Repeater {
            id: repeater
            model: seg.options
            delegate: Item {
                id: option
                required property var modelData
                required property int index
                readonly property bool chosen: index === seg.chosenIndex
                readonly property alias labelWidth: label.implicitWidth
                width: Math.max(Theme.touch, label.implicitWidth + 2 * seg.inset)
                height: row.height

                Rectangle {
                    anchors { fill: parent; topMargin: 6; bottomMargin: 6 }
                    radius: Theme.radiusSmall
                    color: tap.pressed ? Theme.surfacePressed : hover.hovered && !option.chosen ? Theme.surfaceHigh : "transparent"
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                Text {
                    id: label
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: -2
                    text: option.modelData.label
                    color: option.chosen || hover.hovered ? Theme.text : Theme.textDim
                    font.pixelSize: Theme.body
                    font.features: { "tnum": 1 }
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
                TapHandler {
                    id: tap
                    onTapped: {
                        Feedback.select()
                        seg.activated(option.modelData.value)
                    }
                }
            }
        }
    }

    TwoLines {
        // Reading repeater.count makes this re-evaluate once the delegates exist; itemAt() alone does not notify.
        readonly property Item target: seg.chosenIndex >= 0 && seg.chosenIndex < repeater.count ? repeater.itemAt(seg.chosenIndex) : null
        visible: target !== null
        x: target ? target.x + (target.width - target.labelWidth) / 2 : 0
        width: target ? target.labelWidth : 0
        y: seg.height / 2 + 12
        Behavior on x { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
        Behavior on width { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
    }
}
