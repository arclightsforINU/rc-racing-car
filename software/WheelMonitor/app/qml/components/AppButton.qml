import QtQuick
import QtQuick.Controls

// kind: "primary" | "secondary" | "danger" | "ghost". `compact` draws a shorter shape inside the
// same 48 px touch target, so rows of compact and full buttons line up.
AbstractButton {
    id: button
    property string kind: "secondary"
    property string iconPath: ""
    property bool compact: false

    readonly property var look: ({
        primary: { fill: Theme.accent, hover: Qt.lighter(Theme.accent, 1.08), press: Qt.darker(Theme.accent, 1.12), fg: Theme.accentInk, border: "transparent" },
        secondary: { fill: "transparent", hover: Theme.surfaceHigh, press: Theme.surfacePressed, fg: Theme.text, border: Theme.strokeStrong },
        danger: { fill: Theme.red, hover: Qt.lighter(Theme.red, 1.08), press: Qt.darker(Theme.red, 1.12), fg: "#FFFFFF", border: "transparent" },
        ghost: { fill: "transparent", hover: Theme.surfaceHigh, press: Theme.surfacePressed, fg: Theme.text, border: "transparent" }
    })[kind]

    implicitHeight: Theme.touch
    implicitWidth: Math.max(Theme.touch, content.implicitWidth + (text ? (compact ? 32 : 48) : 0))
    focusPolicy: Qt.StrongFocus
    opacity: enabled ? 1 : 0.38
    Behavior on opacity { NumberAnimation { duration: Theme.fast } }

    Connections { target: button; function onClicked() { Feedback.tap() } }

    background: Item {
        Rectangle {
            id: shape
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            height: button.compact ? 36 : parent.height
            radius: Theme.radiusSmall
            color: button.down ? button.look.press : button.hovered ? button.look.hover : button.look.fill
            border.color: button.look.border
            border.width: Theme.hairline
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        Rectangle {
            visible: button.visualFocus
            anchors { fill: shape; margins: -3 }
            radius: Theme.radiusSmall + 2
            color: "transparent"
            border.color: Theme.accent
            border.width: Theme.hairline
        }
    }

    contentItem: Item {
        Row {
            id: content
            anchors.centerIn: parent
            spacing: Theme.gap
            Icon {
                visible: button.iconPath !== ""
                path: button.iconPath
                color: button.look.fg
                size: button.compact ? 16 : 18
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                visible: button.text !== ""
                text: button.text
                color: button.look.fg
                font.pixelSize: button.compact ? Theme.label : Theme.body
                font.weight: Theme.weightLabel
                font.letterSpacing: 0.2
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }
}
