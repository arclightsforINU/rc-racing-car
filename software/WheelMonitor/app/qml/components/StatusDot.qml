import QtQuick

// Status as a 6 px dot: filled for a live state, a ring for "nothing to report".
Rectangle {
    property string tone: "idle"
    readonly property color toneColor: Tone.color(tone)

    implicitWidth: 6
    implicitHeight: 6
    width: 6
    height: 6
    radius: 3
    color: Tone.filled(tone) ? toneColor : "transparent"
    border.color: toneColor
    border.width: Tone.filled(tone) ? 0 : Theme.hairline
    Behavior on color { ColorAnimation { duration: Theme.normal } }
}
