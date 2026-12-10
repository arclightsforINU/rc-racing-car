import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// A labelled single-line text field: text on the window colour over a hairline; focus draws the
// two lines in copper.
ColumnLayout {
    id: field
    property string label
    property string placeholder
    property alias text: input.text
    property alias maxLength: input.maximumLength
    signal accepted()

    spacing: Theme.gap

    function focusInput() { input.forceActiveFocus() }

    Caption { text: field.label }
    TextField {
        id: input
        Layout.fillWidth: true
        implicitHeight: Theme.touch
        leftPadding: 0
        rightPadding: 0
        color: Theme.text
        placeholderText: field.placeholder
        placeholderTextColor: Theme.textFaint
        selectionColor: Theme.alpha(Theme.accent, 0.35)
        selectedTextColor: Theme.text
        font.pixelSize: Theme.heading
        font.weight: Font.Light
        verticalAlignment: TextInput.AlignVCenter
        onAccepted: field.accepted()
        background: Item {}
    }
    Item {
        Layout.fillWidth: true
        implicitHeight: lines.implicitHeight
        Rectangle { width: parent.width; height: Theme.hairline; color: input.hovered ? Theme.strokeStrong : Theme.stroke }
        TwoLines {
            id: lines
            width: parent.width
            opacity: input.activeFocus ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        }
    }
}
