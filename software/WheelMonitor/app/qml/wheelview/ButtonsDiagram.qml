import QtQuick
import QtQuick.Layouts
import "../components"

// The 13 wheel buttons placed like the physical wheel: paddles at the sides, L2/L3 and R2/R3 beside
// them, the D-pad on the left, the four face buttons on the right and 7, 13, 8 in the middle. The
// drawing is a fixed 760 x 270 design scaled to the width it is given (never past `maxScale`).
Item {
    id: diagram
    readonly property var txt: backend.strings
    readonly property var wheel: backend.wheel
    property var jobs: ({})            // button number -> wheel.job.* key; missing: the car does not use it
    property var dpadJobs: ({})        // lit compass direction (0 = up, clockwise in 45 deg steps) -> wheel.dpad.* key

    readonly property int designWidth: 760
    readonly property int designHeight: 270
    readonly property real maxScale: 1.15
    readonly property real fit: Math.min(width / designWidth, maxScale)
    readonly property int roundSize: 50
    readonly property int paddleWidth: 52
    readonly property int paddleHeight: 184
    // Centres of the button bodies in the design.
    readonly property var layout: [
        { n: 1, x: 40, y: 100, paddle: true },
        { n: 2, x: 720, y: 100, paddle: true },
        { n: 10, x: 112, y: 52, tag: "L2" },
        { n: 11, x: 112, y: 170, tag: "L3" },
        { n: 9, x: 648, y: 52, tag: "R2" },
        { n: 12, x: 648, y: 170, tag: "R3" },
        { n: 7, x: 370, y: 32 },
        { n: 13, x: 370, y: 116 },
        { n: 8, x: 370, y: 200 },
        { n: 3, x: 505, y: 30 },
        { n: 5, x: 443, y: 116 },
        { n: 4, x: 567, y: 116 },
        { n: 6, x: 505, y: 202 }
    ]
    readonly property string dpadJob: dpadJobs[compass.lit] !== undefined ? txt["wheel.dpad." + dpadJobs[compass.lit]] : ""

    implicitHeight: designHeight * fit

    function pressed(number) { return wheel.present && (wheel.buttons & (1 << (number - 1))) !== 0 }

    Item {
        id: art
        width: diagram.designWidth
        height: diagram.designHeight
        x: (diagram.width - width * diagram.fit) / 2
        scale: diagram.fit
        transformOrigin: Item.TopLeft

        Repeater {
            model: diagram.layout
            delegate: PadButton {
                required property var modelData
                number: modelData.n
                tag: modelData.tag || ""
                paddle: modelData.paddle === true
                bodyWidth: paddle ? diagram.paddleWidth : diagram.roundSize
                bodyHeight: paddle ? diagram.paddleHeight : diagram.roundSize
                x: modelData.x - width / 2
                y: modelData.y - bodyHeight / 2
                job: diagram.jobs[modelData.n] ? diagram.txt["wheel.job." + diagram.jobs[modelData.n]] : ""
                unusedText: diagram.txt["wheel.job.unused"]
                pressed: diagram.pressed(modelData.n)
            }
        }
        Compass {
            id: compass
            x: 150; y: 28
            width: 170; height: 170
            present: diagram.wheel.present
            dpad: diagram.wheel.dpad
            centreText: diagram.txt["wheel.dpad.centre"]
            jobText: diagram.dpadJob
        }
        Text {
            x: compass.x; y: compass.y + compass.height + 12
            width: compass.width
            text: diagram.txt["wheel.dpad.legend"]
            color: Theme.textFaint
            font.pixelSize: Theme.label
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }
    }
}
