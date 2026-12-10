import QtQuick
import "../components"

// The pre-drive checklist: one row per thing that must be true before the car can be driven.
// Each row is { key, tone, value, detail }: `value` is the fact (device, port, rate), `detail`
// the state in one line or, when something is wrong, the fix.
QtObject {
    id: checks

    readonly property var txt: backend.strings
    readonly property var wheel: backend.wheel
    readonly property var link: backend.link
    readonly property var car: backend.car
    readonly property var session: backend.session
    readonly property var settings: backend.settings

    // What each carlink Limit asks of the driver: whether it is normal, and the line that says what to do.
    readonly property var limits: ({
        gear: { tone: "ok", fix: "connect.fix.gear" },
        pot: { tone: "ok", fix: "hint.hint_pot" },
        park: { tone: "ok", fix: "hint.hint_select_gear" },
        ignition_off: { tone: "warn", fix: "hint.hint_start" },
        arming: { tone: "warn", fix: "hint.hint_arming" },
        time_stop: { tone: "warn", fix: "hint.hint_time_stop" },
        throttle_held: { tone: "warn", fix: "hint.hint_release_accel" },
        link_lost: { tone: "warn", fix: "connect.fix.link_lost" },
        rear_stop: { tone: "warn", fix: "connect.fix.rear_stop" },
        front_obstacle: { tone: "warn", fix: "connect.fix.front_obstacle" },
        front_fault: { tone: "warn", fix: "connect.fix.front_fault" },
        not_reported: { tone: "idle", fix: "connect.fix.not_reported" }
    })

    readonly property var chosenPort: backend.ports.find(p => p.device === settings.port)
    readonly property bool linked: link.running && link.connected

    function row(key, tone, value, detail) { return { key: key, tone: tone, value: value, detail: detail } }

    function wheelRow() {
        if (wheel.present) return row("wheel", "ok", wheel.name, txt["connect.wheel.ok"])
        const why = wheel.problem ? " (" + wheel.problem + ")" : ""
        return row("wheel", "fail", "", txt["connect.wheel.missing"] + why)
    }
    // The text of a fault (carlink.faults key, worded for the port kind) is the self-check's.
    function faultText(key) { return txt["health.reason." + key] }
    function portRow() {
        if (settings.port === "") return row("port", "fail", "", txt["connect.port.none"])
        if (!chosenPort && !linked) return row("port", "warn", settings.port, txt["connect.port.absent." + link.portKind])
        return row("port", "ok", settings.port, chosenPort && chosenPort.description ? chosenPort.description : txt["connect.port.ok"])
    }
    function linkRow() {
        if (link.portFault !== "") return row("link", "fail", "", faultText(link.portFault))
        if (linked) return row("link", "ok", link.baud + " " + txt["connect.baud.unit"], txt["connect.link.ok"])
        return row("link", "idle", "", txt[settings.port === "" ? "connect.link.needPort" : "connect.link.press"])
    }
    function carRow() {
        if (link.carFault !== "") return row("car", "fail", "", faultText(link.carFault))
        if (link.carAnswering) return row("car", "ok", Fmt.num(link.rxHz) + " " + txt["unit.hz"], txt["connect.car.ok"])
        return row("car", "idle", "", txt[link.running ? "connect.car.waiting" : "connect.car.idle"])
    }
    function driverRow() {
        if (session.mayDrive) return row("driver", "ok", session.user.name, txt["auth.mayDrive"])
        return row("driver", "warn", txt["auth.viewOnly"], txt["connect.driver.guest"])
    }
    function limitRow() {
        if (!link.carAnswering) return row("limit", "idle", "", txt["connect.limit.waiting"])
        const spec = limits[car.limit]
        return row("limit", spec.tone, txt["limit." + car.limit], txt[spec.fix])
    }

    readonly property var rows: [wheelRow(), portRow(), linkRow(), carRow(), driverRow(), limitRow()]
    // What stops the car being driven right now; quiet rows (not checked yet) are not listed.
    readonly property var blockers: rows.filter(r => Tone.loud(r.tone))
    readonly property int passed: rows.filter(r => r.tone === "ok").length
    readonly property string worst: Tone.worst(rows.map(r => r.tone))
    // The first row of the worst tone: the most useful thing to tell the driver.
    readonly property var firstUnmet: rows.find(r => r.tone === worst)
    readonly property bool driving: link.carAnswering && session.mayDrive && car.ignition && car.gear !== "P"
    // "driving" | "ready" | "notReady"
    readonly property string state: driving ? "driving" : passed === rows.length ? "ready" : "notReady"
}
