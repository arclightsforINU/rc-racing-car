import QtQuick
import QtQuick.Layouts
import "../components"

// Top bar: the time, then only the states that are active or need attention now, and the
// notifications button. Nothing is shown for a state that is fine (DESIGN.md rule 1).
Item {
    id: bar
    signal notificationsRequested()
    readonly property var txt: backend.strings
    readonly property var link: backend.link
    readonly property var wheel: backend.wheel
    readonly property bool replaying: backend.replay.active === true
    readonly property int unseen: backend.alerts.filter(a => !a.dismissed && a.level > 0).length
    property date now: new Date()

    // In priority order; each shows while `when()` holds. They are functions so that the 20 ms
    // backend refresh re-evaluates each Pill's bindings instead of rebuilding the Repeater.
    // Link quality counts as weak below 80 %.
    readonly property var indicators: [
        { tone: "accent", when: () => backend.demo.on, text: () => txt["demo.badge"] },
        { tone: "red", when: () => link.running && link.noResponse, text: () => txt["status.carSilent"] },
        { tone: "amber", when: () => link.running && !link.noResponse && link.quality < 80, text: () => txt["status.car"] + " " + link.quality + "%" },
        { tone: "textDim", when: () => !link.running && !replaying, text: () => txt["status.notConnected"] },
        { tone: "amber", when: () => !wheel.present, text: () => txt["status.noWheel"] },
        { tone: "amber", when: () => backend.session.guest === true, text: () => txt["auth.viewOnly"] },
        { tone: "amber", when: () => replaying, text: () => txt["status.replay"] },
        { tone: "red", when: () => link.running && link.logPath !== "", text: () => txt["status.recording"] },
        { tone: "textDim", when: () => backend.settings.volume === 0, text: () => txt["status.sound"], icon: Icons.volumeX },
        { tone: "textDim", when: () => backend.muted === true && backend.settings.volume !== 0, text: () => txt["status.muted"], icon: Icons.volumeX }
    ]

    height: Theme.statusBarHeight
    Timer { interval: 1000; running: true; repeat: true; onTriggered: bar.now = new Date() }

    RowLayout {
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: 16 }
        spacing: Theme.gap * 3

        Text {
            text: Qt.formatTime(bar.now, "HH:mm")
            color: Theme.text
            font.pixelSize: Theme.heading
            font.weight: Font.Light
            font.features: { "tnum": 1 }
        }
        Item { Layout.fillWidth: true }
        Repeater {
            model: bar.indicators
            delegate: Pill {
                required property var modelData
                visible: modelData.when()
                text: modelData.text()
                tone: Theme[modelData.tone]
                iconPath: modelData.icon || ""
            }
        }
        IconButton {
            iconPath: Icons.bell
            badge: bar.unseen
            badgeColor: backend.alerts.some(a => a.level >= 2 && !a.dismissed) ? Theme.red : Theme.amber
            onClicked: bar.notificationsRequested()
        }
    }
    Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: Theme.hairline; color: Theme.stroke }
}
