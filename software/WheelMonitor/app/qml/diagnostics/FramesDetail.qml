import QtQuick
import QtQuick.Layouts
import "../components"

// The last control frame sent and the last status frame received.
ColumnLayout {
    id: section
    signal copyRequested(string text)

    readonly property var txt: backend.strings
    readonly property var link: backend.link
    readonly property int controlBytes: 14
    readonly property int statusBytes: 24

    spacing: Theme.gap * 3

    FrameView {
        Layout.fillWidth: true
        title: section.txt["diag.frames.tx"]
        info: section.controlBytes + " " + section.txt["unit.bytes"] + ", " + Fmt.num(section.link.intervalMs) + " " + section.txt["unit.ms"]
        fields: FrameLayouts.control
        hex: section.link.txHex
        onCopyRequested: section.copyRequested(hex)
    }
    FrameView {
        Layout.fillWidth: true
        title: section.txt["diag.frames.rx"]
        info: section.statusBytes + " " + section.txt["unit.bytes"] + ", " + Fmt.num(FrameLayouts.statusIntervalMs) + " " + section.txt["unit.ms"]
        fields: FrameLayouts.status
        hex: section.link.rxHex
        onCopyRequested: section.copyRequested(hex)
    }
    FrameLegend {}
}
