import QtQuick

// Turns the wheel's D-pad and paddles into discrete key events for sign-in screens. Every press
// is detected on its leading edge, and edges seen while disabled are consumed so a button held
// when a screen appears does not fire.
QtObject {
    id: keys
    property bool enabled: true
    // A direction step; dx, dy are -1, 0 or 1 (y grows downwards).
    signal moved(int dx, int dy)
    signal pressed()
    signal deleted()

    readonly property int dpadCentred: 0xFFFF
    readonly property int dpadSector: 9000          // hundredths of a degree per compass step
    readonly property int leftPaddleBit: 0
    readonly property int rightPaddleBit: 1
    // Compass step 0 up, 1 right, 2 down, 3 left.
    readonly property var stepX: [0, 1, 0, -1]
    readonly property var stepY: [-1, 0, 1, 0]

    readonly property int dpad: backend.wheel.dpad === undefined ? dpadCentred : backend.wheel.dpad
    readonly property int buttons: backend.wheel.buttons === undefined ? 0 : backend.wheel.buttons
    readonly property int compass: dpad === dpadCentred ? -1 : Math.floor((dpad + dpadSector / 2) / dpadSector) % 4
    property int seenButtons: buttons

    onCompassChanged: {
        if (compass >= 0 && enabled) moved(stepX[compass], stepY[compass])
    }
    onButtonsChanged: {
        var rising = buttons & ~seenButtons
        seenButtons = buttons
        if (!enabled) return
        if (rising & (1 << rightPaddleBit)) pressed()
        if (rising & (1 << leftPaddleBit)) deleted()
    }
}
