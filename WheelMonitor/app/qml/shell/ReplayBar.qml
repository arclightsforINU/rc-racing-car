import QtQuick
import QtQuick.Layouts
import "../components"

// Transport for a replayed run; it drives every screen through the same backend maps.
Rectangle {
    id: bar
    readonly property var txt: backend.strings
    readonly property var replay: backend.replay
    readonly property var speeds: [0.5, 1, 2, 4]

    height: replay.active ? 88 : 0
    clip: true
    color: Theme.surface
    Behavior on height { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
    Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top } height: Theme.hairline; color: Theme.stroke }

    RowLayout {
        anchors { fill: parent; leftMargin: Theme.pad; rightMargin: Theme.pad }
        spacing: Theme.pad
        IconButton {
            diameter: 48
            iconPath: bar.replay.playing ? Icons.pause : Icons.play
            active: bar.replay.playing
            onClicked: backend.play(!bar.replay.playing)
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            RowLayout {
                Layout.fillWidth: true
                Text { text: bar.replay.name; color: Theme.textDim; font.pixelSize: Theme.label; elide: Text.ElideMiddle; Layout.fillWidth: true }
                Text {
                    text: Fmt.clock(bar.replay.positionS) + " / " + Fmt.clock(bar.replay.durationS)
                    color: Theme.textDim; font.pixelSize: Theme.label; font.features: { "tnum": 1 }
                }
            }
            AppSlider {
                Layout.fillWidth: true
                from: 0
                to: Math.max(bar.replay.durationS, 0.001)
                value: bar.replay.positionS
                onMoved: backend.seek(value)
            }
        }
        Segmented {
            options: bar.speeds.map(s => ({ value: s, label: s + "x" }))
            value: bar.replay.speed
            onActivated: (v) => backend.setSpeed(v)
        }
        AppButton { text: bar.txt["action.close"]; kind: "ghost"; compact: true; onClicked: backend.closeRun() }
    }
}
