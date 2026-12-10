import QtQuick
import QtQuick.Shapes
import "../components"

// Top-down twin of the car in the drawing frame of CarGeometry (millimetres, origin on the centre line at the
// front end), in flat matte greys with hairline detail. The parent scales and places it.
Item {
    id: twin
    property var car: ({})

    // Software steering limit of the car (body brief section 3): +-100 % is this many degrees at the wheel.
    readonly property real steerMaxDeg: 13
    readonly property real steerDeg: (car.steering || 0) * steerMaxDeg / 100
    property real shownSteerDeg: steerDeg
    Behavior on shownSteerDeg { SmoothedAnimation { velocity: 120 } }

    // The tyres roll with the output (stage 1 reports no speed), G units a second: full output stays under the
    // speed where the tread, 7 apart, would strobe at 60 frames a second.
    readonly property real rollRate: (car.output || 0) * 2
    property real shownRollRate: rollRate
    Behavior on shownRollRate { SmoothedAnimation { velocity: 120 } }
    property real roll: 0
    FrameAnimation {
        running: twin.shownRollRate !== 0 && twin.visible
        onTriggered: twin.roll += twin.shownRollRate * frameTime
    }

    readonly property bool turnLeftLit: car.left === true || car.hazard === true
    readonly property bool turnRightLit: car.right === true || car.hazard === true
    readonly property bool lowBeamLit: car.headlight === true && car.highBeam !== true
    readonly property bool highBeamLit: car.highBeam === true

    readonly property color shellTone: Theme.night ? "#2A2927" : "#CFCAC2"
    readonly property color roofTone: Theme.night ? "#353330" : "#DCD7CF"
    readonly property color lineTone: Theme.night ? "#5F5A54" : "#8B847C"
    readonly property color glassTone: Theme.night ? "#0D0D0C" : "#3A3733"

    // Light on the ground: warm white low beams, wide and short, the two fans meeting ahead of the car; cooler
    // high beams, narrower for their length and reaching past the top of the view. In the light theme a white pool would not show on the pale ground, so it is tinted.
    readonly property color lowBeamTone: Theme.night ? "#FFEFD0" : "#D9952A"
    readonly property color highBeamTone: Theme.night ? "#E4EDFF" : "#3F78CF"
    readonly property color reverseTone: Theme.night ? "#F4F1EC" : "#6F6962"

    // ---- headlight beams ----
    Repeater {
        model: [-1, 1]
        delegate: Item {
            required property int modelData
            x: modelData * CarGeometry.headX
            y: CarGeometry.noseG + 1.5
            Beam {
                lit: twin.lowBeamLit
                tone: twin.lowBeamTone
                length: 140; startWidth: 14; endWidth: 230; hotSpot: 0.3
                strength: Theme.night ? 0.5 : 0.4
            }
            Beam {
                lit: twin.highBeamLit
                tone: twin.highBeamTone
                length: 320; startWidth: 12; endWidth: 210; hotSpot: 0.42
                strength: Theme.night ? 0.55 : 0.36
            }
        }
    }

    // ---- tyres ----
    Repeater {
        model: [
            { side: -1, axle: 0 }, { side: 1, axle: 0 }, { side: -1, axle: 1 }, { side: 1, axle: 1 }
        ]
        delegate: Tyre {
            required property var modelData
            x: modelData.side * CarGeometry.trackHalf - width / 2
            y: CarGeometry.axlesG[modelData.axle] - height / 2
            rotation: modelData.axle === 0 ? twin.shownSteerDeg : 0
            roll: twin.roll
        }
    }

    // ---- acrylic parts: front face with the lamps, side panels, top spines ----
    Shape {
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: twin.lineTone
            strokeWidth: 1
            cosmeticStroke: true
            fillColor: Theme.night ? "#1C1B19" : "#E6E1D9"
            PathRectangle {
                x: -CarGeometry.bumperHalfWidth; y: CarGeometry.noseG
                width: 2 * CarGeometry.bumperHalfWidth; height: 3
            }
        }
        ShapePath {
            strokeColor: Theme.alpha(twin.lineTone, 0.8)
            strokeWidth: 1
            cosmeticStroke: true
            fillColor: "transparent"
            PathSvg {
                path: "M -85.25 -12 L -85.25 404 M 85.25 -12 L 85.25 404 " +
                      "M -24 404 L -24 " + CarGeometry.spineTipG + " M 24 404 L 24 " + CarGeometry.spineTipG
            }
        }
    }

    // ---- body shell: flat skins, a lighter roof, hairline seams and outline ----
    Shape {
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: "transparent"
            fillColor: twin.shellTone
            PathSvg { path: CarGeometry.shellPath }
        }
        ShapePath {
            strokeColor: "transparent"
            fillColor: twin.roofTone
            PathRectangle {
                x: -CarGeometry.halfWidth; y: CarGeometry.roofStartG
                width: 2 * CarGeometry.halfWidth; height: CarGeometry.roofEndG - CarGeometry.roofStartG
            }
        }
        ShapePath {
            strokeColor: Theme.alpha(twin.lineTone, 0.7)
            strokeWidth: 1
            cosmeticStroke: true
            fillColor: "transparent"
            PathSvg { path: CarGeometry.seamPath }
        }
        ShapePath {
            strokeColor: twin.lineTone
            strokeWidth: 1
            cosmeticStroke: true
            joinStyle: ShapePath.RoundJoin
            fillColor: "transparent"
            PathSvg { path: CarGeometry.shellPath }
        }
    }

    // ---- LCD window (acrylic cover), the LCD under it, light sensor hole ----
    Shape {
        id: glass
        readonly property real glassLeft: -CarGeometry.windowHalfWidth
        readonly property real glassTop: CarGeometry.windowStartG
        readonly property real glassWidth: 2 * CarGeometry.windowHalfWidth
        readonly property real glassHeight: CarGeometry.windowEndG - CarGeometry.windowStartG
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: twin.lineTone
            strokeWidth: 1
            cosmeticStroke: true
            fillColor: twin.glassTone
            PathRectangle { x: glass.glassLeft; y: glass.glassTop; width: glass.glassWidth; height: glass.glassHeight; radius: 2 }
        }
    }
    Shape {
        opacity: twin.car.ignition === true ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.slow } }
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: "transparent"
            fillColor: Theme.alpha(Theme.accent, 0.38)
            PathRectangle { x: -12.5; y: glass.glassTop + 4.5; width: 25; height: glass.glassHeight - 9 }
        }
    }
    Shape {
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: twin.lineTone
            strokeWidth: 1
            cosmeticStroke: true
            fillColor: twin.glassTone
            PathAngleArc {
                centerX: 0; centerY: CarGeometry.sensorHoleG
                radiusX: CarGeometry.sensorHoleDia / 2; radiusY: CarGeometry.sensorHoleDia / 2
                startAngle: 0; sweepAngle: 360
            }
        }
    }

    // ---- wiper: parked along the window's front edge, sweeping when the car's wiper is on ----
    Item {
        id: wiper
        readonly property real sweepEndDeg: CarGeometry.wiperParkDeg - CarGeometry.wiperSweepDeg
        readonly property bool wiping: twin.car.wiper > 0
        x: CarGeometry.wiperPivotX
        y: CarGeometry.wiperPivotG
        rotation: CarGeometry.wiperParkDeg

        onWipingChanged: wiping ? parkAnimation.stop() : parkAnimation.start()
        NumberAnimation { id: parkAnimation; target: wiper; property: "rotation"; to: CarGeometry.wiperParkDeg; duration: Theme.slow; easing.type: Easing.InOutCubic }
        SequentialAnimation {
            running: wiper.wiping && wiper.visible
            loops: Animation.Infinite
            NumberAnimation { target: wiper; property: "rotation"; to: wiper.sweepEndDeg; duration: 420; easing.type: Easing.InOutSine }
            NumberAnimation { target: wiper; property: "rotation"; to: CarGeometry.wiperParkDeg; duration: 420; easing.type: Easing.InOutSine }
            PauseAnimation { duration: twin.car.wiper === 1 ? 1600 : 0 }
        }

        Shape {
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: Theme.textDim
                strokeWidth: 1.5
                cosmeticStroke: true
                fillColor: "transparent"
                PathSvg { path: "M 3 0 L " + CarGeometry.wiperArmLength + " 0" }
            }
            ShapePath {
                strokeColor: twin.lineTone
                strokeWidth: 1
                cosmeticStroke: true
                fillColor: twin.shellTone
                PathAngleArc { centerX: 0; centerY: 0; radiusX: 3.5; radiusY: 3.5; startAngle: 0; sweepAngle: 360 }
            }
        }
    }

    // ---- rear sonar: two transducers poking out of RP ----
    Repeater {
        model: [-1, 1]
        delegate: Shape {
            required property int modelData
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: twin.lineTone
                strokeWidth: 1
                cosmeticStroke: true
                fillColor: Theme.night ? "#3A3733" : "#BDB5AB"
                PathAngleArc {
                    centerX: modelData * CarGeometry.sonarHalfPitch; centerY: CarGeometry.tailG + 1
                    radiusX: CarGeometry.sonarCanRadius; radiusY: CarGeometry.sonarCanRadius * 0.55
                    startAngle: 0; sweepAngle: 360
                }
            }
        }
    }

    // ---- lamps ----
    Beam {
        x: CarGeometry.reverseX; y: CarGeometry.tailG
        direction: 1
        lit: twin.car.reverse === true
        tone: twin.reverseTone
        length: 80; startWidth: 8; endWidth: 70
        strength: Theme.night ? 0.3 : 0.26
    }
    Lamp { x: -CarGeometry.headX; y: CarGeometry.noseG + 1.5; lit: twin.lowBeamLit || twin.highBeamLit }
    Lamp { x: CarGeometry.headX; y: CarGeometry.noseG + 1.5; lit: twin.lowBeamLit || twin.highBeamLit }
    Lamp { x: -CarGeometry.frontTurnX; y: CarGeometry.noseG + 1.5; tone: Theme.amber; lit: twin.turnLeftLit }
    Lamp { x: CarGeometry.frontTurnX; y: CarGeometry.noseG + 1.5; tone: Theme.amber; lit: twin.turnRightLit }
    Lamp { x: CarGeometry.rearTurnLeftX; y: CarGeometry.tailG - 1.5; tone: Theme.amber; lit: twin.turnLeftLit }
    Lamp { x: CarGeometry.rearTurnRightX; y: CarGeometry.tailG - 1.5; tone: Theme.amber; lit: twin.turnRightLit }
    Lamp { x: -CarGeometry.rearTailX; y: CarGeometry.tailG - 1.5; tone: Theme.red; lit: twin.car.brake === true }
    Lamp { x: CarGeometry.rearTailX; y: CarGeometry.tailG - 1.5; tone: Theme.red; lit: twin.car.brake === true }
    Lamp { x: CarGeometry.reverseX; y: CarGeometry.tailG; lit: twin.car.reverse === true; lensRadius: 2.4 }
}
