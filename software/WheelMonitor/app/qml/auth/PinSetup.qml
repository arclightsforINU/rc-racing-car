import QtQuick
import QtQuick.Layouts
import "../components"

// Choosing a new PIN: enter it, enter it again, and completed(pin) when both match.
ColumnLayout {
    id: setup
    readonly property var txt: backend.strings
    property real keySize: 72
    property bool showHeading: true
    property bool confirming: false
    property string first: ""
    signal completed(string pin)

    spacing: 14

    function restart() {
        confirming = false
        first = ""
        pad.clear()
    }

    Text {
        Layout.alignment: Qt.AlignHCenter
        visible: setup.showHeading
        text: setup.confirming ? setup.txt["auth.pin.confirm"] : setup.txt["auth.pin.create"]
        color: Theme.text
        font.pixelSize: Theme.heading
        font.weight: Font.Light
    }

    PinPad {
        id: pad
        Layout.alignment: Qt.AlignHCenter
        keySize: setup.keySize
        status: setup.txt["auth.pin.rule"]
        statusColor: Theme.textDim
        onEdited: { status = setup.txt["auth.pin.rule"]; statusColor = Theme.textDim }
        onSubmitted: (pin) => {
            if (!setup.confirming) {
                setup.first = pin
                setup.confirming = true
                Feedback.tap()
                clear()
                return
            }
            if (pin === setup.first) {
                setup.completed(pin)
                return
            }
            setup.restart()
            Feedback.error()
            fail(setup.txt["auth.pin.mismatch"])
        }
    }
}
