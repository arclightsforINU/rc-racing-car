import QtQuick
import QtQuick.Layouts
import "../components"

// The face on the car's LCD and why the car shows it. The car reports the rule's priority number
// (status frame byte 9): number 5 is the left or the right face and is told apart by the steering
// sign; number 6 covers the idle and blink faces, which differ for 150 ms every 4 s, so it is drawn
// as idle; number 7 is the greeting, whose two lines arrive in car.lcdText (undefined until the
// bridge sends it).
Disclosure {
    id: row
    readonly property var txt: backend.strings
    readonly property var car: backend.car
    readonly property int greetingNumber: 7
    readonly property int lcdMaxWidth: 280
    readonly property var faces: ({
        lost: { pupil: " x ", mouth: "      ....      " },
        brake: { pupil: " O ", mouth: "       oo       " },
        back: { pupil: " < ", mouth: "       --       " },
        fast: { pupil: " ^ ", mouth: "       :D       " },
        left: { pupil: "o  ", mouth: "       __       " },
        right: { pupil: "  o", mouth: "       __       " },
        idle: { pupil: " o ", mouth: "       __       " }
    })
    readonly property var keyByNumber: ({ 1: "lost", 2: "brake", 3: "back", 4: "fast", 6: "idle", 7: "greeting" })
    readonly property int number: car.present ? car.face : 0
    readonly property string key: number === 5 ? (car.steering < 0 ? "left" : "right") : (keyByNumber[number] || "")
    readonly property var face: faces[key] || null
    readonly property var greeting: car.lcdText || ["", ""]
    readonly property bool known: face !== null || key === "greeting"
    readonly property var lines: key === "greeting" ? greeting
        : face === null ? ["", ""] : ["  (" + face.pupil + ")  (" + face.pupil + ")  ", face.mouth]

    visible: number > 0
    label: txt["car.panel.face"]
    summary: known ? txt["car.face." + key] : txt["car.face.unknown"].replace("%1", number)

    ColumnLayout {
        spacing: Theme.gap
        LcdTile {
            Layout.preferredWidth: row.lcdMaxWidth
            Layout.maximumWidth: row.lcdMaxWidth
            lit: row.known
            lines: row.lines
        }
        Text {
            visible: row.known
            text: row.known ? txt["car.faceRule." + row.key] : ""
            color: Theme.textDim
            font.pixelSize: Theme.label
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
    }
}
