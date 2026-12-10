pragma Singleton
import QtQuick

// Number formatting for every screen. A missing value (null or undefined) is "--", never 0.
QtObject {
    readonly property string none: "--"

    function num(value, digits) {
        if (value === null || value === undefined) return none
        return Number(value).toFixed(digits === undefined ? 0 : digits)
    }
    function signed(value, digits) {
        if (value === null || value === undefined) return none
        var text = Number(value).toFixed(digits === undefined ? 0 : digits)
        return value > 0 ? "+" + text : text
    }
    function volts(millivolts) {
        return millivolts === null || millivolts === undefined ? none : (millivolts / 1000).toFixed(2)
    }
    function clock(seconds) {
        if (seconds === null || seconds === undefined) return none
        var s = Math.max(0, Math.floor(seconds))
        var m = Math.floor(s / 60)
        return m + ":" + String(s % 60).padStart(2, "0")
    }
    // Side and amount of a -100..100 steering value ("Left 14 %"); `txt` is the strings map.
    function steering(pct, txt) {
        if (pct === null || pct === undefined) return none
        var side = pct === 0 ? "car.drive.centre" : pct < 0 ? "car.drive.left" : "car.drive.right"
        return txt[side] + " " + Math.abs(pct) + " " + txt["unit.pct"]
    }
    function hex4(value) {
        return value === null || value === undefined ? none : "0x" + Number(value).toString(16).toUpperCase().padStart(4, "0")
    }
    function timeOfDay(epochSeconds) {
        return Qt.formatTime(new Date(epochSeconds * 1000), "HH:mm:ss")
    }
}
