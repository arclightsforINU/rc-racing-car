pragma Singleton
import QtQuick
import "../components"

// The RC car in millimetres: body cover v5 and the chassis of design/scripts/cover.py and
// design/src/model3d.js (frame of share/RC-car-body-brief.md section 2).
// Drawing frame: x grows to the car's right, y grows rearward from the car's front end (G), so a
// point at Y mm left of the centre line and G mm from the front is drawn at (-Y, G).
QtObject {
    // ---- body (cover v5) ----
    readonly property real noseG: -24            // outer face of FP
    readonly property real tailG: 401            // outer face of RP
    readonly property real halfWidth: 86.8       // skins K3-K9
    readonly property real bumperHalfWidth: 82   // FP
    readonly property real spineTipG: 417.5      // top spines SL2/SR2 reach past RP
    // Plan outline of the skins: K1/K2 hood, shoulder at rib R2 (G 24), straight sides to RP.
    readonly property string shellPath:
        "M -52 -24 L 52 -24 C 62 -24 68 -17 70 -8 L 70 14 C 70 19 76 22 86.8 30 L 86.8 392 " +
        "Q 86.8 401 77 401 L -77 401 Q -86.8 401 -86.8 392 L -86.8 30 C -76 22 -70 19 -70 14 " +
        "L -70 -8 C -68 -17 -62 -24 -52 -24 Z"
    // Rib planes (G) where the skins meet, with the half width of the skin edge there: R1, R2, R3, R4, R5, R6, R7, R8.
    readonly property var seams: [[-12.9, 66], [24, 80], [87.1, 86.8], [112.1, 86.8], [202.5, 86.8], [260.5, 86.8], [304.5, 86.8], [380.5, 86.8]]
    readonly property string seamPath: seams.map(s => "M " + (-s[1]) + " " + s[0] + " L " + s[1] + " " + s[0]).join(" ")
    readonly property real roofStartG: 112.1     // roof skin K5 (the highest part) from R4 to R5
    readonly property real roofEndG: 202.5

    // ---- chassis ----
    readonly property var axlesG: [72, 336]
    readonly property real trackHalf: 86         // wheel centre
    readonly property real wheelRadius: 35
    readonly property real wheelWidth: 26

    // ---- LCD window cover (acrylic 2 mm) and light sensor hole ----
    readonly property real windowStartG: 115.7
    readonly property real windowEndG: 195.9
    readonly property real windowHalfWidth: 20.3
    readonly property real sensorHoleG: 242.5
    readonly property real sensorHoleDia: 6

    // ---- wiper: SG90 beside the slot of K5R, arm over the window ----
    readonly property real wiperPivotX: 28.9
    readonly property real wiperPivotG: 126.6
    readonly property real wiperArmLength: 36
    readonly property real wiperParkDeg: 180     // screen angle: 0 = right, clockwise
    readonly property real wiperSweepDeg: 80

    // ---- lamps (5 mm LEDs): x positions of the brief's Y values mirrored into the drawing frame ----
    readonly property real headX: 63.5
    readonly property real frontTurnX: 74.5
    readonly property real rearTailX: 63.5
    readonly property real rearTurnLeftX: -75
    readonly property real rearTurnRightX: 74
    readonly property real reverseX: 59.5
    readonly property real lampRadius: 3.4       // LED rim 2.9, drawn a little larger to read

    // ---- rear sonar HC-SR04: two 16 mm transducers 26 apart poking out of RP ----
    readonly property real sonarFaceG: 407
    readonly property real sonarHalfPitch: 13
    readonly property real sonarCanRadius: 8

    // The car blocks reverse output at this distance (carlink.car_rules.REAR_STOP_CM).
    readonly property real rearStopCm: 15


    // Distances on screen are compressed: a true 100 cm would be longer than the whole car.
    readonly property var sonarCm: [0, 15, 30, 60, 100]
    readonly property var sonarMm: [0, 24, 48, 84, 120]
    function sonarRadius(cm) {
        var c = Math.max(0, Math.min(cm, Zones.rangeCm))
        for (var i = 1; i < sonarCm.length; ++i)
            if (c <= sonarCm[i])
                return sonarMm[i - 1] + (sonarMm[i] - sonarMm[i - 1]) * (c - sonarCm[i - 1]) / (sonarCm[i] - sonarCm[i - 1])
        return sonarMm[sonarMm.length - 1]
    }
}
