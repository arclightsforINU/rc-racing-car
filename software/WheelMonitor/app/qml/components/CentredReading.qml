import QtQuick

// A large number with its unit after it on the same baseline. Centred where it is placed: the pair, from the number's
// first character to the unit's last; or, with unitHangs, the number alone, the unit hanging after it, for a number
// that stands on one axis with captions above and below it.
Item {
    id: reading
    property string text: ""
    property bool unitHangs: false
    property color numberColor: Theme.text
    property int numberSize: Theme.display
    property string unit: ""        // empty: no unit
    property int unitSize: Theme.heading

    readonly property real unitGap: numberSize * 0.06
    readonly property real unitReach: unit === "" ? 0 : unitGap + unitLabel.implicitWidth

    implicitWidth: number.implicitWidth + (unitHangs ? 2 : 1) * unitReach
    implicitHeight: number.implicitHeight

    Text {
        id: number
        x: reading.unitHangs ? reading.unitReach : 0
        text: reading.text
        color: reading.numberColor
        font.pixelSize: reading.numberSize
        font.weight: Theme.weightDisplay
        font.features: { "tnum": 1 }
    }
    Text {
        id: unitLabel
        visible: reading.unit !== ""
        anchors { left: number.right; leftMargin: reading.unitGap; baseline: number.baseline }
        text: reading.unit
        color: Theme.textFaint
        font.pixelSize: reading.unitSize
    }
}
