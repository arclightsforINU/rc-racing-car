import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// PIN entry: 4 to 6 dots, a 3x4 keypad of hairline keys, the keyboard, and the wheel (D-pad
// moves between keys, right paddle presses the focused key, left paddle deletes). The owner
// reacts to submitted(pin) and answers with fail(text) or clear().
FocusScope {
    id: pad
    readonly property var txt: backend.strings
    readonly property int minLength: 4
    readonly property int maxLength: 6
    readonly property int columns: 3
    readonly property int digitZero: 10               // key index of "0"
    readonly property int deleteKey: 9
    readonly property int enterKey: 11

    property string pin: ""
    property bool busy: false                          // ignores every input, e.g. during a lockout
    property bool wheelEnabled: true
    property bool showHint: true
    property real keySize: 64
    property string status: ""
    property color statusColor: Theme.textDim
    property bool wrong: false                         // dots read red until the next edit
    property int cursor: 4                             // wheel focus, starts on "5"
    property bool cursorShown: false                   // the focus shows once the wheel is used

    signal submitted(string pin)
    signal edited()

    // Rows of the keypad: digits 1-9, then delete, 0, enter.
    readonly property var keys: [
        { kind: "digit", value: "1" }, { kind: "digit", value: "2" }, { kind: "digit", value: "3" },
        { kind: "digit", value: "4" }, { kind: "digit", value: "5" }, { kind: "digit", value: "6" },
        { kind: "digit", value: "7" }, { kind: "digit", value: "8" }, { kind: "digit", value: "9" },
        { kind: "delete", value: "" }, { kind: "digit", value: "0" }, { kind: "enter", value: "" }
    ]
    readonly property real keyWidth: keySize * 1.3
    readonly property int keySpacing: 10
    readonly property int statusExtra: 120             // the status and hint lines may be wider than the keys
    readonly property real keysWidth: columns * keyWidth + (columns - 1) * keySpacing
    readonly property int dotSize: 12
    readonly property int shakeDistance: 10
    readonly property int shakeMs: 70
    readonly property int flashMs: 260

    implicitWidth: keysWidth + statusExtra
    implicitHeight: col.implicitHeight

    function clear() { pin = "" }

    // A wrong entry: shake the dots, show the text and start again.
    function fail(text) {
        status = text
        statusColor = Theme.red
        wrong = true
        pin = ""
        shake.restart()
    }

    function press(index) {
        if (busy) return
        var key = keys[index]
        keyItems.itemAt(index).flash()
        // A submitting Enter is answered by whoever handles the PIN (welcome, denied, next step), not by a tap.
        if (key.kind === "enter" && pin.length >= minLength) {
            submitted(pin)
            return
        }
        Feedback.tap()
        if (key.kind === "digit" && pin.length < maxLength) setPin(pin + key.value)
        else if (key.kind === "delete") setPin(pin.slice(0, -1))
    }

    function setPin(value) {
        pin = value
        wrong = false
        edited()
    }

    function moveCursor(dx, dy) {
        var row = Math.floor(cursor / columns) + dy
        var column = cursor % columns + dx
        cursorShown = true
        if (row < 0 || row >= keys.length / columns || column < 0 || column >= columns) return
        cursor = row * columns + column
    }

    Keys.onPressed: (event) => {
        if (busy) return
        var digit = event.key - Qt.Key_0
        if (digit >= 0 && digit <= 9) press(digit === 0 ? digitZero : digit - 1)
        else if (event.key === Qt.Key_Backspace || event.key === Qt.Key_Delete) press(deleteKey)
        else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) press(enterKey)
        else return
        cursorShown = false
        event.accepted = true
    }

    WheelKeys {
        enabled: pad.wheelEnabled && pad.visible && !pad.busy
        onMoved: (dx, dy) => pad.moveCursor(dx, dy)
        onPressed: { pad.cursorShown = true; pad.press(pad.cursor) }
        onDeleted: { pad.cursorShown = true; pad.press(pad.deleteKey) }
    }

    ColumnLayout {
        id: col
        width: parent.width
        spacing: Theme.gap * 2

        Row {
            id: dots
            Layout.alignment: Qt.AlignHCenter
            spacing: 18
            height: pad.dotSize + 12
            transform: Translate { id: shift }
            Repeater {
                model: Math.max(pad.minLength, pad.pin.length)
                delegate: Rectangle {
                    required property int index
                    readonly property bool filled: index < pad.pin.length
                    width: pad.dotSize; height: pad.dotSize
                    anchors.verticalCenter: parent.verticalCenter
                    radius: width / 2
                    color: filled ? (pad.wrong ? Theme.red : Theme.text) : "transparent"
                    border.color: pad.wrong ? Theme.red : filled ? Theme.text : Theme.strokeStrong
                    border.width: Theme.hairline
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
            }
        }
        SequentialAnimation {
            id: shake
            NumberAnimation { target: shift; property: "x"; to: -pad.shakeDistance; duration: pad.shakeMs }
            NumberAnimation { target: shift; property: "x"; to: pad.shakeDistance; duration: pad.shakeMs * 2 }
            NumberAnimation { target: shift; property: "x"; to: -pad.shakeDistance / 2; duration: pad.shakeMs * 2 }
            NumberAnimation { target: shift; property: "x"; to: 0; duration: pad.shakeMs; easing.type: Easing.InOutCubic }
        }

        Text {
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: pad.width
            Layout.preferredHeight: Theme.label * 1.6
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            text: pad.status
            color: pad.statusColor
            font.pixelSize: Theme.label
            wrapMode: Text.WordWrap
        }

        Grid {
            Layout.alignment: Qt.AlignHCenter
            columns: pad.columns
            spacing: pad.keySpacing
            Repeater {
                id: keyItems
                model: pad.keys
                delegate: AbstractButton {
                    id: key
                    required property var modelData
                    required property int index
                    readonly property bool enter: modelData.kind === "enter"
                    readonly property bool ready: !enter || pad.pin.length >= pad.minLength
                    readonly property bool focused: pad.cursorShown && pad.cursor === index
                    function flash() { tap.restart() }

                    width: pad.keyWidth; height: pad.keySize
                    focusPolicy: Qt.NoFocus
                    enabled: !pad.busy
                    opacity: enabled ? 1 : 0.4
                    Behavior on opacity { NumberAnimation { duration: Theme.fast } }
                    onPressed: pad.cursorShown = false
                    onClicked: pad.press(index)

                    background: Rectangle {
                        radius: Theme.radiusSmall
                        color: key.enter && key.ready ? Theme.accent : "transparent"
                        border.color: key.focused ? Theme.accent : key.enter && key.ready ? "transparent" : Theme.stroke
                        border.width: Theme.hairline
                        Behavior on color { ColorAnimation { duration: Theme.fast } }
                        Rectangle {
                            anchors.fill: parent
                            radius: parent.radius
                            color: key.pressed ? Theme.surfacePressed : Theme.surfaceHigh
                            opacity: key.pressed ? 1 : key.hovered ? 0.8 : 0
                            visible: !(key.enter && key.ready)
                            Behavior on opacity { NumberAnimation { duration: Theme.fast } }
                        }
                        Rectangle {
                            id: wash
                            anchors.fill: parent
                            radius: parent.radius
                            color: Theme.accent
                            opacity: 0
                            NumberAnimation on opacity { id: tap; running: false; from: 0.28; to: 0; duration: pad.flashMs; easing.type: Easing.InOutCubic }
                        }
                    }
                    contentItem: Item {
                        Text {
                            visible: key.modelData.kind === "digit"
                            anchors.centerIn: parent
                            text: key.modelData.value
                            color: Theme.text
                            font.pixelSize: Theme.title
                            font.weight: Font.Light
                            font.features: { "tnum": 1 }
                        }
                        Icon {
                            visible: key.modelData.kind !== "digit"
                            anchors.centerIn: parent
                            path: key.enter ? Icons.check : Icons.backspace
                            size: 24
                            strokeWidth: 1.5
                            color: key.enter ? (key.ready ? Theme.accentInk : Theme.textFaint) : Theme.textDim
                        }
                    }
                }
            }
        }

        RowLayout {
            visible: pad.showHint
            Layout.alignment: Qt.AlignHCenter
            Layout.fillWidth: false     // a nested layout fills by default, which would push its content left
            Layout.topMargin: Theme.gap
            spacing: Theme.gap
            Icon { id: hintIcon; path: Icons.steeringWheel; size: 16; strokeWidth: 1.5; color: Theme.textFaint }
            // Its own width, so the row is as wide as its content and stays centred; it wraps only when
            // the pad is narrower than the sentence.
            Text {
                text: pad.txt["auth.pin.hint"]
                color: Theme.textFaint
                font.pixelSize: Theme.caption
                wrapMode: Text.WordWrap
                Layout.maximumWidth: pad.width - hintIcon.width - parent.spacing
            }
        }
    }

    onVisibleChanged: if (visible) forceActiveFocus()
    Component.onCompleted: forceActiveFocus()
}
