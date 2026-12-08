import QtQuick
import "../components"

// The car's 16x2 character LCD. It depicts a physical part, so its backlit blue is the same in
// both themes. `lines` are two strings of up to 16 characters; `lit` false shows the unpowered glass.
Item {
    id: lcd
    property var lines: ["", ""]
    property bool lit: true

    readonly property int columns: 16
    readonly property int rows: 2
    readonly property int bezel: 8
    readonly property real cellWidth: (width - 2 * bezel) / columns
    readonly property real cellHeight: cellWidth * 1.55
    readonly property color glassLit: "#1D55D0"
    readonly property color cellLit: "#2766E0"
    readonly property color glassOff: "#2A2826"
    readonly property color cellOff: "#302D2A"
    readonly property color ink: "#F2F8FF"

    implicitHeight: 2 * bezel + rows * cellHeight + 2
    implicitWidth: 260

    Rectangle {
        anchors.fill: parent
        radius: Theme.radiusSmall
        color: "#0A0A0A"
        border.color: Theme.strokeStrong
        border.width: Theme.hairline
    }
    Rectangle {
        anchors { fill: parent; margins: lcd.bezel - 3 }
        radius: 2
        color: lcd.lit ? lcd.glassLit : lcd.glassOff
        Behavior on color { ColorAnimation { duration: Theme.normal } }
    }
    Grid {
        x: lcd.bezel
        y: lcd.bezel + 1
        columns: lcd.columns
        Repeater {
            model: lcd.columns * lcd.rows
            delegate: Item {
                id: cell
                required property int index
                width: lcd.cellWidth
                height: lcd.cellHeight
                Rectangle {
                    anchors { fill: parent; margins: 1 }
                    color: lcd.lit ? lcd.cellLit : lcd.cellOff
                    Behavior on color { ColorAnimation { duration: Theme.normal } }
                    Text {
                        anchors.centerIn: parent
                        text: lcd.lit ? (lcd.lines[Math.floor(cell.index / lcd.columns)] || "").charAt(cell.index % lcd.columns) : ""
                        color: lcd.ink
                        font.family: Theme.mono
                        font.pixelSize: lcd.cellHeight * 0.62
                    }
                }
            }
        }
    }
}
