pragma Singleton
import QtQuick

// How one result looks. ok: green, idle / off: nothing to report (faint ring), warn: amber (drivable
// but limited), fail: red (nothing works until fixed). Severity orders them for "worst of".
QtObject {
    readonly property var table: ({
        ok: { color: Theme.green, filled: true, severity: 0 },
        idle: { color: Theme.textFaint, filled: false, severity: 1 },
        off: { color: Theme.textFaint, filled: false, severity: 1 },
        warn: { color: Theme.amber, filled: true, severity: 2 },
        fail: { color: Theme.red, filled: true, severity: 3 }
    })

    function color(tone) { return table[tone].color }
    function filled(tone) { return table[tone].filled }
    // Tones that tint their own text; the quiet ones leave it dim.
    function loud(tone) { return table[tone].severity >= 2 }
    function worst(tones) {
        return tones.reduce((a, b) => table[b].severity > table[a].severity ? b : a, "ok")
    }
}
