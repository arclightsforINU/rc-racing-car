import QtQuick
import QtQuick.Layouts
import "../components"

// The answer to "what state is the car in?": the gear and the output as large numerals, then what
// holds the output, in words. The two thin lines under them are the output against its gear cap
// and the steering demand.
ColumnLayout {
    id: hero
    readonly property var txt: backend.strings
    readonly property var car: backend.car
    readonly property bool present: car.present === true
    readonly property string gear: present && car.gear !== "" ? car.gear : ""
    // Colour of the limit: a normal state is plain, a restriction that needs the driver is amber, a stop is red.
    readonly property var limitTones: ({
        link_lost: Theme.red, time_stop: Theme.red, rear_stop: Theme.red,
        arming: Theme.amber, throttle_held: Theme.amber, pot: Theme.amber,
        front_obstacle: Theme.amber, front_fault: Theme.amber
    })
    readonly property string limit: present ? car.limit : ""
    readonly property color limitTone: limitTones[limit] || Theme.text
    // The cap applies to the output's own direction: negative in R, positive in the forward gears.
    readonly property real capMark: car.capPct === null || car.capPct === undefined ? NaN : (car.gear === "R" ? -car.capPct : car.capPct)
    readonly property int gaugeWidth: 360

    spacing: Theme.gap * 4

    RowLayout {
        spacing: Theme.gap * 6
        ColumnLayout {
            spacing: Theme.gap
            Caption { text: txt["car.drive.gear"] }
            Text {
                id: gearNumeral
                text: hero.gear !== "" ? hero.gear : Fmt.none
                color: hero.gear !== "" ? Theme.text : Theme.textFaint
                font.pixelSize: Theme.displayXL
                font.weight: Theme.weightDisplay
            }
        }
        ColumnLayout {
            // Shares the gear numeral's baseline: the gap under a baseline grows with the font size.
            Layout.alignment: Qt.AlignBottom
            Layout.bottomMargin: (gearNumeral.height - gearNumeral.baselineOffset) / gearNumeral.font.pixelSize * (Theme.displayXL - Theme.display)
            spacing: Theme.gap
            Caption { text: txt["car.drive.output"] }
            Readout {
                value: hero.present ? Fmt.signed(car.output) : Fmt.none
                unit: txt["unit.pct"]
                size: Theme.display
                weight: Theme.weightDisplay
            }
        }
    }

    ColumnLayout {
        visible: hero.present
        Layout.fillWidth: true
        Layout.maximumWidth: hero.gaugeWidth
        spacing: Theme.gap * 2
        BipolarBar { Layout.fillWidth: true; value: hero.present ? car.output : null; markAt: hero.capMark }
        RowLayout {
            Layout.fillWidth: true
            Caption { text: txt["car.drive.steering"]; Layout.fillWidth: true }
            Text {
                text: hero.present ? Fmt.steering(car.steering, txt) : Fmt.none
                color: Theme.textDim
                font.pixelSize: Theme.label
                font.features: { "tnum": 1 }
            }
        }
        BipolarBar { Layout.fillWidth: true; value: hero.present ? car.steering : null }
    }

    ColumnLayout {
        Layout.fillWidth: true
        Layout.maximumWidth: hero.gaugeWidth + Theme.gap * 10
        spacing: Theme.gap
        Caption { text: txt["car.drive.limit"] }
        Text {
            text: hero.present ? txt["limit." + hero.limit] : txt["car.state.waiting"]
            color: hero.present ? hero.limitTone : Theme.textDim
            font.pixelSize: Theme.title
            font.weight: Font.Light
            Layout.fillWidth: true
            elide: Text.ElideRight
        }
        Text {
            text: !hero.present ? txt["car.state.waitingNote"] : hero.limit === "" ? "" : txt["car.limitNote." + hero.limit]
            color: Theme.textDim
            font.pixelSize: Theme.body
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
    }
}
