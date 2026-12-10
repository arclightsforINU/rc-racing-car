import QtQuick
import QtQuick.Layouts
import "../components"

// Short messages for the result of an action (an error opening a port, a saved setting).
// Alerts about the car never come here: they are AlertBanner cards.
Item {
    id: host
    readonly property int showMs: 4200
    anchors.fill: parent
    z: 1000

    function show(level, text) {
        if (level === "error") Feedback.error()
        model.append({ level: level, text: text, born: Date.now() })
        if (model.count > 3) model.remove(0)
    }

    ListModel { id: model }
    Timer {
        interval: 250; repeat: true; running: model.count > 0
        onTriggered: {
            while (model.count && Date.now() - model.get(0).born > host.showMs) model.remove(0)
        }
    }

    Column {
        anchors { bottom: parent.bottom; bottomMargin: 96; horizontalCenter: parent.horizontalCenter }
        spacing: 12
        add: Transition { NumberAnimation { properties: "opacity"; from: 0; to: 1; duration: Theme.normal } NumberAnimation { properties: "y"; from: 20; duration: Theme.normal; easing.type: Easing.InOutCubic } }
        Repeater {
            model: model
            delegate: Panel {
                id: toast
                required property string level
                required property string text
                readonly property color tone: level === "error" ? Theme.red : Theme.textDim
                raised: true
                padding: 14
                width: Math.min(560, label.implicitWidth + 84)
                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: 4
                    spacing: 12
                    Icon { path: toast.level === "error" ? Icons.circleAlert : Icons.circleCheck; color: toast.tone; size: 20 }
                    Text { id: label; text: toast.text; color: Theme.text; font.pixelSize: Theme.body; elide: Text.ElideRight; Layout.fillWidth: true }
                }
            }
        }
    }
}
