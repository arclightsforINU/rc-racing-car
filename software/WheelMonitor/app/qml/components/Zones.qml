pragma Singleton
import QtQuick

// How close an obstacle is, as the driver reads it: red up to nearCm, amber up to farCm, green beyond, and the
// sonar's drawn range. The one rule for the rear and front distance on the Drive screen, its sonar and the camera
// overlay, and the rear beep stages (carlink.sound.REAR_*_CM repeat these three numbers; tests/test_zones.py
// compares them). Not the car's own rule: carlink.car_rules.REAR_STOP_CM blocks reverse.
QtObject {
    readonly property real nearCm: 30
    readonly property real farCm: 60
    readonly property real rangeCm: 100
    readonly property var colors: [Theme.red, Theme.amber, Theme.green]

    // 0 red, 1 amber, 2 green; -1 without a reading.
    function index(cm) {
        return cm === null || cm === undefined ? -1 : cm <= nearCm ? 0 : cm <= farCm ? 1 : 2
    }
    function color(cm, none) { return cm === null || cm === undefined ? none : colors[index(cm)] }
    function isClose(cm) { return cm !== null && cm !== undefined && cm <= farCm }
}
