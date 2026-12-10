import QtQuick
import QtQuick.Controls

// An icon-only button with an optional count badge. The visible circle is `diameter`; the touch
// target never shrinks below Theme.touch. Only `active` fills the circle (copper).
AbstractButton {
    id: button
    property string iconPath
    property color tint: Theme.textDim
    property int badge: 0
    property color badgeColor: Theme.red
    property bool active: false
    property real diameter: 44

    readonly property color fg: active ? Theme.accentInk : hovered ? Theme.text : tint

    implicitWidth: Math.max(diameter, Theme.touch)
    implicitHeight: Math.max(diameter, Theme.touch)
    focusPolicy: Qt.StrongFocus

    Connections { target: button; function onClicked() { Feedback.tap() } }

    background: Item {
        Rectangle {
            anchors.centerIn: parent
            width: button.diameter; height: width; radius: width / 2
            color: button.active ? (button.down ? Qt.darker(Theme.accent, 1.12) : button.hovered ? Qt.lighter(Theme.accent, 1.08) : Theme.accent)
                 : button.down ? Theme.surfacePressed : button.hovered ? Theme.surfaceHigh : "transparent"
            border.color: button.visualFocus ? Theme.accent : "transparent"
            border.width: Theme.hairline
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
    }
    contentItem: Item {
        Icon {
            id: glyph
            anchors.centerIn: parent
            path: button.iconPath
            size: Math.round(button.diameter * 0.5)
            color: button.fg
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        Rectangle {
            visible: button.badge > 0
            x: glyph.x + glyph.width - width / 2
            y: glyph.y - height / 2 + 2
            width: Math.max(16, count.implicitWidth + 8); height: 16
            radius: 8
            color: button.badgeColor
            Text {
                id: count
                anchors.centerIn: parent
                text: button.badge > 99 ? "99+" : button.badge
                color: "#FFFFFF"
                font.pixelSize: 10
                font.weight: Theme.weightLabel
                font.features: { "tnum": 1 }
            }
        }
    }
}
