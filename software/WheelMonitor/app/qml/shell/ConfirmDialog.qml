import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// One modal question. ask({ title, body, confirmText, danger, onConfirm }).
Popup {
    id: dialog
    readonly property var txt: backend.strings
    property var options: ({})

    function ask(opts) { options = opts; open(); Feedback.open() }

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 460
    modal: true
    focus: true
    padding: 0
    closePolicy: Popup.CloseOnEscape
    Overlay.modal: Rectangle { color: Theme.scrim }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.normal; easing.type: Easing.InOutCubic } }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.fast } }
    background: Item {}

    contentItem: Panel {
        raised: true
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 12
            Text { text: dialog.options.title || ""; color: Theme.text; font.pixelSize: Theme.heading; font.weight: Font.DemiBold; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Text { text: dialog.options.body || ""; color: Theme.textDim; font.pixelSize: Theme.body; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            RowLayout {
                Layout.topMargin: 16
                Layout.alignment: Qt.AlignRight
                spacing: Theme.gap
                AppButton { text: dialog.txt["action.cancel"]; onClicked: dialog.close() }
                AppButton {
                    text: dialog.options.confirmText || dialog.txt["action.confirm"]
                    kind: dialog.options.danger ? "danger" : "primary"
                    onClicked: { dialog.close(); if (dialog.options.onConfirm) dialog.options.onConfirm() }
                }
            }
        }
    }
}
