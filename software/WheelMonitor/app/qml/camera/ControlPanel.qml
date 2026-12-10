import QtQuick
import QtQuick.Layouts
import "../components"

// The camera's settings, opened on demand over the right edge of the picture. The camera switch
// is always usable; the rest follows what the camera reports and is dimmed until it does.
Panel {
    id: panel
    readonly property var txt: backend.strings
    property var cam: ({})
    signal closeRequested()

    // The firmware limits the flash LED to 64 of 255 (about 25 %); 100 % of the slider is that cap.
    readonly property int flashCap: 64
    readonly property int qualityWorst: 63      // JPEG quality: lower is better; 10 is the usual best
    readonly property int qualityBest: 10
    readonly property var current: cam.settings
    readonly property bool ready: cam.state === "live" && current.framesize !== null && current.framesize !== undefined
    readonly property var resolutions: [10, 11, 13].map(v => ({ value: v, label: txt["camera.res." + v] }))

    function known(v) { return v !== null && v !== undefined }
    function qualityPct(q) { return known(q) ? Math.round((qualityWorst - q) * 100 / (qualityWorst - qualityBest)) : null }
    function flashPct(v) { return known(v) ? Math.round(Math.min(v, flashCap) * 100 / flashCap) : null }

    raised: true
    spacing: Theme.gap
    title: txt["camera.panel.title"]
    width: 360
    actions: [
        IconButton {
            diameter: 32
            iconPath: Icons.x
            onClicked: panel.closeRequested()
        }
    ]

    SwitchRow {
        Layout.fillWidth: true
        enabled: backend.session.admin === true
        label: panel.txt["camera.control.power"]
        current: panel.cam.enabled
        onToggled: (checked) => backend.setSetting("camera", checked)
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: Theme.gap / 2
        enabled: panel.ready
        opacity: panel.ready ? 1 : 0.4
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }

        Text {
            text: panel.txt["camera.control.resolution"]
            color: Theme.textDim
            font.pixelSize: Theme.body
        }
        Segmented {
            options: panel.resolutions
            value: panel.current.framesize
            onActivated: (v) => backend.setCameraControl("framesize", v)
        }
        SliderRow {
            Layout.fillWidth: true
            label: panel.txt["camera.control.quality"]
            current: panel.qualityPct(panel.current.quality)
            valueText: current === null ? Fmt.none : current + " " + panel.txt["unit.pct"]
            stepSize: 5
            onCommitted: (v) => backend.setCameraControl("quality", panel.qualityWorst - Math.round(v * (panel.qualityWorst - panel.qualityBest) / 100))
        }
        SliderRow {
            Layout.fillWidth: true
            label: panel.txt["camera.control.brightness"]
            current: panel.current.brightness
            from: -2; to: 2
            valueText: Fmt.signed(current)
            onCommitted: (v) => backend.setCameraControl("brightness", v)
        }
        SliderRow {
            Layout.fillWidth: true
            visible: panel.known(panel.current.ledIntensity)
            label: panel.txt["camera.control.flash"]
            current: panel.flashPct(panel.current.ledIntensity)
            valueText: current === null ? Fmt.none : current + " " + panel.txt["unit.pct"]
            stepSize: 5
            onCommitted: (v) => backend.setCameraControl("led_intensity", Math.round(v * panel.flashCap / 100))
        }
        SwitchRow {
            Layout.fillWidth: true
            label: panel.txt["camera.control.mirror"]
            current: panel.current.hmirror
            onToggled: (checked) => backend.setCameraControl("hmirror", checked ? 1 : 0)
        }
        SwitchRow {
            Layout.fillWidth: true
            label: panel.txt["camera.control.flip"]
            current: panel.current.vflip
            onToggled: (checked) => backend.setCameraControl("vflip", checked ? 1 : 0)
        }
    }

    Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }

    // What the stream measures; a dash until it has.
    RowLayout {
        Layout.fillWidth: true
        spacing: Theme.gap * 3
        Readout {
            label: panel.txt["camera.info.size"]
            value: panel.cam.width ? Fmt.num(panel.cam.width) + "x" + Fmt.num(panel.cam.height) : Fmt.none
            size: Theme.body
        }
        Readout {
            label: panel.txt["camera.info.rate"]
            value: panel.cam.state === "live" ? Fmt.num(panel.cam.fps) : Fmt.none
            unit: panel.txt["camera.unit.fps"]
            size: Theme.body
        }
        Readout {
            label: panel.txt["camera.info.age"]
            value: panel.cam.state === "live" ? Fmt.num(panel.cam.ageMs) : Fmt.none
            unit: panel.txt["unit.ms"]
            size: Theme.body
        }
    }
    Text {
        Layout.fillWidth: true
        text: panel.cam.recordError !== "" ? panel.txt["camera.recording.error"] + ": " + panel.cam.recordError
            : panel.txt[panel.cam.recording ? "camera.recording.on" : "camera.recording.off"]
        color: panel.cam.recordError !== "" ? Theme.red : Theme.textFaint
        font.pixelSize: Theme.label
        wrapMode: Text.WordWrap
    }
    Text {
        Layout.fillWidth: true
        visible: panel.cam.controlError !== ""
        text: panel.txt["camera.control.error"] + ": " + panel.cam.controlError
        color: Theme.amber
        font.pixelSize: Theme.label
        wrapMode: Text.WordWrap
    }
}
