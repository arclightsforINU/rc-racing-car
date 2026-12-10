import QtQuick
import QtQuick.Layouts
import "../components"
import "../diagnostics"

// Is anything wrong? The answer large, then what needs attention. Everything else is one tap away,
// one section open at a time: all systems, the car's console, link numbers, raw frames, status bits,
// controls and plots.
ScrollPage {
    id: page

    readonly property var txt: backend.strings
    readonly property var link: backend.link
    readonly property int gap: 32
    // The section that is open ("" = none).
    property string open: ""

    maxContentWidth: 1280
    gutter: Theme.margin
    spacing: gap

    readonly property string tone: Health.state === "empty" ? "idle" : Health.state
    readonly property var lastLine: Health.consoleLines.length > 0 ? Health.consoleLines[Health.consoleLines.length - 1] : null
    readonly property string headline: ({ ok: "diag.status.ok", warn: "diag.status.warn", fail: "diag.status.fail" })[Health.state] || ""
    function describe(pairs) {
        return pairs.filter(c => c[0] > 0).map(c => c[0] + " " + (txt["health.state." + c[1]] || c[1])).join(", ")
    }
    // What needs attention, and what is simply fine or not fitted.
    readonly property string alarms: describe([[Health.faults, "fail"], [Health.warnings, "warn"]])
    readonly property string quiet: describe([[Health.fine, "ok"], [Health.absent, "off"]])

    function copy(text) {
        backend.copyText(text)
        app.toast("info", txt["diag.copied"])
    }
    function toggle(key) { open = open === key ? "" : key }

    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.gap * 4
        ColumnLayout {
            Layout.fillWidth: true
            spacing: Theme.gap
            Text {
                text: Health.state === "empty" ? Fmt.none : page.txt[page.headline]
                color: Health.state === "empty" ? Theme.textFaint : Theme.text
                font.pixelSize: Theme.display
                font.weight: Theme.weightDisplay
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: Theme.title
                Layout.fillWidth: true
            }
            TwoLines { Layout.topMargin: Theme.gap }
            RowLayout {
                spacing: Theme.gap * 1.5
                Layout.topMargin: Theme.gap
                StatusDot { tone: page.tone }
                Text {
                    text: Health.state === "empty" ? page.txt["diag.health.empty"] : page.alarms || page.quiet
                    color: Tone.loud(page.tone) ? Tone.color(page.tone) : Theme.textDim
                    font.pixelSize: Theme.body
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                }
            }
        }
        AppButton {
            Layout.preferredWidth: 200
            Layout.preferredHeight: 56
            Layout.alignment: Qt.AlignVCenter
            text: page.txt["diag.export"]
            iconPath: Icons.download
            enabled: typeof backend.exportReport === "function"
            onClicked: backend.exportReport()
        }
    }

    Panel {
        visible: Health.problems.length > 0
        title: page.txt["diag.health.problems"]
        Layout.fillWidth: true
        spacing: 0
        Repeater {
            model: Health.problems.length
            delegate: BlockerRow {
                required property int index
                readonly property var item: Health.problems[index]
                tone: item.state
                title: Health.name(item)
                detail: Health.detail(item)
                Layout.fillWidth: true
            }
        }
    }

    CircuitEntry { Layout.fillWidth: true }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 0
        Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
        Disclosure {
            label: page.txt["diag.systems.title"]
            summary: page.quiet
            expanded: page.open === "systems"
            flick: page
            Layout.fillWidth: true
            onToggled: page.toggle("systems")
            SystemsList {}
        }
        Disclosure {
            label: page.txt["diag.console.title"]
            summary: page.lastLine ? page.lastLine.text : page.txt["diag.console.none"]
            expanded: page.open === "console"
            flick: page
            Layout.fillWidth: true
            onToggled: page.toggle("console")
            ConsoleView { onCopyRequested: (text) => page.copy(text) }
        }
        Disclosure {
            label: page.txt["diag.link.title"]
            summary: page.link.running ? page.link.quality + "%, " + Fmt.num(page.link.txHz) + " / " + Fmt.num(page.link.rxHz) + " " + page.txt["unit.hz"]
                                       : page.txt["status.notConnected"]
            expanded: page.open === "link"
            flick: page
            Layout.fillWidth: true
            onToggled: page.toggle("link")
            LinkDetail {}
        }
        Disclosure {
            label: page.txt["diag.frames.title"]
            expanded: page.open === "frames"
            flick: page
            Layout.fillWidth: true
            onToggled: page.toggle("frames")
            FramesDetail { onCopyRequested: (text) => page.copy(text) }
        }
        Disclosure {
            label: page.txt["diag.bits.title"]
            summary: backend.car.present && backend.car.live ? Fmt.hex4(backend.car.statusBits) : Fmt.none
            expanded: page.open === "bits"
            flick: page
            Layout.fillWidth: true
            onToggled: page.toggle("bits")
            BitGrid { bits: backend.car.statusBits; live: backend.car.present && backend.car.live }
        }
        Disclosure {
            label: page.txt["diag.ctl.title"]
            expanded: page.open === "controls"
            flick: page
            Layout.fillWidth: true
            onToggled: page.toggle("controls")
            ControlsDetail {}
        }
        Disclosure {
            label: page.txt["diag.charts.title"]
            expanded: page.open === "plots"
            flick: page
            Layout.fillWidth: true
            onToggled: page.toggle("plots")
            ChartsDetail {}
        }
    }
}
