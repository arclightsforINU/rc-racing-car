import QtQuick
import QtQuick.Layouts
import "../components"

// The distance behind, speed and battery, but only the ones this car measures; opened, the same
// values and a note on what it does not measure.
Disclosure {
    id: row
    readonly property var txt: backend.strings
    readonly property var car: backend.car
    // The distance where the beeps start is the sonar range; carlink.car_rules.REAR_STOP_CM blocks reverse output.
    readonly property int rearWarnCm: Zones.rangeCm
    readonly property int rearStopCm: 15

    readonly property bool rearKnown: car.rearCm !== null && car.rearCm !== undefined
    readonly property color rearTone: !rearKnown ? Theme.text : car.rearCm <= rearStopCm ? Theme.red : car.rearCm <= rearWarnCm ? Theme.amber : Theme.text
    readonly property var sensors: [
        { name: "car.sensor.rear", value: car.rearCm, text: Fmt.num(car.rearCm), unit: "unit.cm", tone: rearTone },
        { name: "car.sensor.front", value: car.frontCm, text: Fmt.num(car.frontCm), unit: "unit.cm", tone: Theme.text },
        { name: "car.sensor.speed", value: car.speedCmS, text: Fmt.num(car.speedCmS), unit: "unit.cmS", tone: Theme.text },
        { name: "car.sensor.battery", value: car.batteryMv, text: Fmt.volts(car.batteryMv), unit: "unit.v", tone: car.batteryStop ? Theme.red : car.batteryWarning ? Theme.amber : Theme.text }
    ]
    readonly property var measured: sensors.filter(sensor => sensor.value !== null && sensor.value !== undefined)
    readonly property var missing: sensors.filter(sensor => sensor.value === null || sensor.value === undefined)

    visible: car.present && (measured.length > 0 || car.sensorFault)
    label: txt["car.panel.sensors"]
    summary: car.sensorFault ? txt["car.sensor.fault"] : measured.map(sensor => txt[sensor.name] + " " + sensor.text + " " + txt[sensor.unit]).join(" \u00B7 ")
    summaryColor: car.sensorFault ? Theme.amber : rearTone

    ColumnLayout {
        spacing: Theme.gap
        Repeater {
            model: row.measured
            delegate: DetailLine {
                required property var modelData
                label: row.txt[modelData.name]
                value: modelData.text + " " + row.txt[modelData.unit]
                tone: modelData.tone
            }
        }
        LevelBar {
            visible: row.rearKnown
            Layout.fillWidth: true
            fraction: row.rearKnown ? 1 - car.rearCm / row.rearWarnCm : 0
            tone: row.rearTone === Theme.text ? Theme.accent : row.rearTone
        }
        Text {
            visible: row.missing.length > 0
            text: row.txt["car.sensor.notMeasured"].replace("%1", row.missing.map(sensor => row.txt[sensor.name]).join(", "))
            color: Theme.textFaint
            font.pixelSize: Theme.label
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
    }
}
