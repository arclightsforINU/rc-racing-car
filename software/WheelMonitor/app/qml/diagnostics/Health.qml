pragma Singleton
import QtQuick

// backend.health read for the screen: [{ key, state: "ok"|"warn"|"fail"|"off", detail }]. Until the
// backend provides it the list is empty and nothing warns.
QtObject {
    readonly property var items: backend.health || []
    readonly property var problems: items.filter(h => h.state === "warn" || h.state === "fail")
    readonly property var consoleLines: backend.link.console || []

    // The row name and the detail line: the reason, then ": " and the backend's own text if it has any.
    function name(item) { return backend.strings["health." + item.key] || item.key }
    function detail(item) {
        const reason = backend.strings["health.reason." + item.reason] || item.reason || ""
        return item.text ? (reason ? reason + ": " : "") + item.text : reason
    }

    function count(state) { return items.filter(h => h.state === state).length }

    readonly property int faults: count("fail")
    readonly property int warnings: count("warn")
    readonly property int fine: count("ok")
    readonly property int absent: count("off")
    // "ok" | "warn" | "fail" | "empty"
    readonly property string state: items.length === 0 ? "empty" : faults > 0 ? "fail" : warnings > 0 ? "warn" : "ok"
}
