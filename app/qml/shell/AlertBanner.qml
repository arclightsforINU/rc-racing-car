import QtQuick
import QtQuick.Layouts
import "../components"

// The most severe alert not yet dismissed, as a card under the status bar (ISO 2575 colour by
// level). Warnings and cautions stay until dismissed or cleared; info cards dismiss themselves
// after INFO_SHOW_MS, as Android Automotive's heads-up notifications do (8 s).
Item {
    id: banner
    readonly property var txt: backend.strings
    readonly property var open: backend.alerts.filter(a => !a.dismissed)
    readonly property var current: open.length ? open[0] : null

    // Closes the alert the banner shows; false when it shows none.
    function dismissShown() {
        if (!current) return false
        backend.dismiss(current.key)
        return true
    }
    // What the card shows: the last alert, held while the card fades out after it clears.
    property var shown: null
    onCurrentChanged: if (current !== null) shown = current
    readonly property int infoShowMs: 8000
    readonly property var icons: [Icons.info, Icons.circleAlert, Icons.triangleAlert]

    width: 620
    height: card.height
    visible: opacity > 0
    opacity: current !== null ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }

    Timer {
        interval: banner.infoShowMs
        running: banner.current !== null && banner.current.level === 0
        onTriggered: if (banner.current) backend.dismiss(banner.current.key)
    }

    Panel {
        id: card
        width: parent.width
        // The card slides, not the banner: Main.qml anchors the banner itself.
        y: banner.current !== null ? 0 : -16
        Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }
        raised: true
        padding: 20
        accentEdge: banner.shown ? Theme.levelColor(banner.shown.level) : "transparent"
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Icon {
                Layout.alignment: Qt.AlignTop
                Layout.topMargin: 1
                size: 24
                color: banner.shown ? Theme.levelColor(banner.shown.level) : Theme.textDim
                path: banner.shown ? banner.icons[banner.shown.level] : ""
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Text {
                    text: banner.shown ? banner.txt["alert." + banner.shown.key + ".title"] : ""
                    color: Theme.text
                    font.pixelSize: Theme.heading
                    font.weight: Theme.weightLabel
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                }
                Text {
                    text: banner.shown ? banner.txt["alert." + banner.shown.key + ".body"] : ""
                    color: Theme.textDim
                    font.pixelSize: Theme.body
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
            AppButton {
                visible: banner.open.length > 1
                kind: "ghost"
                compact: true
                text: "+" + (banner.open.length - 1)
                onClicked: app.openNotifications()
            }
            IconButton {
                Layout.alignment: Qt.AlignTop
                Layout.topMargin: -12
                Layout.rightMargin: -12
                diameter: 40
                iconPath: Icons.x
                onClicked: banner.dismissShown()
            }
        }
    }
}
