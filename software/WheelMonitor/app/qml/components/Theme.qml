pragma Singleton
import QtQuick

// Design tokens. Status colours follow ISO 2575 meanings: red = act now, amber = act soon,
// green = a system is on, blue = high beam. Text pairs keep at least 4.5:1 contrast on their
// surface (ISO 15008 asks 5:1 at night, 3:1 in daylight; WCAG AA is 4.5:1).
QtObject {
    id: theme

    // Set by Main.qml from backend.night (the theme setting, or the headlights in "headlights").
    property bool night: true

    // Warm neutrals (no blue tint) and one copper accent; see DESIGN.md "copper night".
    readonly property color bg: night ? "#0A0A0A" : "#F2EFEA"
    readonly property color bgRaised: night ? "#0F0F0F" : "#ECE8E2"
    readonly property color bgDeep: night ? "#050505" : "#E7E2DB"
    readonly property color surface: night ? "#151514" : "#FBF9F6"
    readonly property color surfaceHigh: night ? "#1D1C1B" : "#F1EDE7"
    readonly property color surfacePressed: night ? "#262524" : "#E5E0D9"
    readonly property real shadowOpacity: night ? 0.55 : 0.12
    readonly property color stroke: night ? "#262422" : "#DDD7CF"
    readonly property color strokeStrong: night ? "#3B3733" : "#BDB5AB"
    readonly property color text: night ? "#EFECE8" : "#1B1917"
    readonly property color textDim: night ? "#A39D96" : "#5F5952"
    readonly property color textFaint: night ? "#6F6A64" : "#8B847C"
    readonly property color accent: night ? "#C8946A" : "#9C6338"
    readonly property color accentInk: night ? "#160F0A" : "#FFFFFF"
    readonly property color scrim: night ? "#CC000000" : "#59000000"

    readonly property color red: night ? "#E5484D" : "#C8312F"
    readonly property color amber: night ? "#E8A33D" : "#A86400"
    readonly property color green: night ? "#46B97E" : "#2E7D4F"
    readonly property color blue: night ? "#5B8DEF" : "#2F5FC4"
    readonly property color off: night ? "#2B2926" : "#D6D0C8"

    // Avatar ring colours (users.User.color indexes this), muted to sit beside the copper. None may
    // equal the accent: the selected avatar's copper ring must not look like a colour.
    readonly property var avatarColors: ["#9C93B8", "#8C9EB5", "#B58A9A", "#A8A27A", "#7FA88E", "#B88C6A", "#8FA7A3", "#9E9A95"]

    function alpha(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }

    // carlink.alerts.Level: 0 info, 1 caution, 2 warning.
    function levelColor(level) { return level >= 2 ? red : level === 1 ? amber : text }

    readonly property string font: "Pretendard Variable"
    readonly property string mono: "JetBrains Mono"

    // Type scale (px). Glance values on the Drive screen use display sizes; nothing a driver must
    // read while driving goes below `body`.
    readonly property int displayXL: 120
    readonly property int display: 72
    readonly property int title: 28
    readonly property int heading: 20
    readonly property int body: 17
    readonly property int label: 13
    readonly property int caption: 12
    readonly property int weightDisplay: Font.ExtraLight
    readonly property int weightLabel: Font.Medium
    readonly property real labelSpacing: 1.4

    readonly property int gap: 8
    readonly property int pad: 24
    readonly property int margin: 32         // page margins
    readonly property int radius: 6
    readonly property int radiusSmall: 4
    readonly property int hairline: 1
    readonly property int lineGap: 3         // between the two lines of TwoLines
    readonly property int touch: 48          // minimum touch target

    readonly property int statusBarHeight: 56
    readonly property int railWidth: 96

    readonly property int fast: 140
    readonly property int normal: 280
    readonly property int slow: 480
}
