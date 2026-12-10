import QtQuick
import QtQuick.Controls
import "../components"

// A single-line text field. The value is committed when the user finishes editing (Return or
// leaving the field), so a half-typed address is never sent to the settings.
TextField {
    id: field
    signal committed(string value)

    implicitWidth: 240
    implicitHeight: Theme.touch
    leftPadding: Theme.gap * 1.5
    rightPadding: Theme.gap * 1.5
    color: Theme.text
    selectionColor: Theme.accent
    selectedTextColor: Theme.accentInk
    font.pixelSize: Theme.body
    font.features: { "tnum": 1 }
    verticalAlignment: TextInput.AlignVCenter
    selectByMouse: true
    onEditingFinished: committed(text.trim())

    background: Rectangle {
        radius: Theme.radiusSmall
        color: "transparent"
        border.width: Theme.hairline
        border.color: field.activeFocus ? Theme.accent : field.hovered ? Theme.textFaint : Theme.strokeStrong
        Behavior on border.color { ColorAnimation { duration: Theme.fast } }
    }
}
