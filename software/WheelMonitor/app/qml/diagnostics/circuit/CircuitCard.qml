import QtQuick
import QtQuick.Layouts
import "../../components"

// One circuit of the design page's "1단계 점검" section: what the part does, what to check, the
// wiring path and the drawings dimmed to this circuit. Texts and pictures come from design/src/check.js.
ColumnLayout {
    id: card

    property string circuitId
    property bool compact: false
    readonly property var txt: backend.strings
    // Reading the language and the theme here makes the card follow a change of either.
    readonly property var info: (backend.settings.language, backend.night, backend.circuitInfo(circuitId))
    property string drawing: "pins"
    property bool pathOpen: !compact

    visible: info !== null && info !== undefined
    spacing: Theme.gap * 2

    Text {
        visible: !card.compact
        Layout.fillWidth: true
        text: info ? info.job : ""
        textFormat: Text.RichText
        color: Theme.textDim
        font.pixelSize: Theme.body
        wrapMode: Text.WordWrap
    }
    Caption { text: info ? info.checkTitle : ""; Layout.topMargin: Theme.gap; Layout.fillWidth: true }
    Repeater {
        model: info ? info.check : []
        delegate: RowLayout {
            required property string modelData
            Layout.fillWidth: true
            spacing: Theme.gap * 1.5
            Text { text: "-"; color: Theme.accent; font.pixelSize: Theme.body; Layout.alignment: Qt.AlignTop }
            Text {
                Layout.fillWidth: true
                text: modelData
                textFormat: Text.RichText
                color: Theme.text
                font.pixelSize: Theme.body
                wrapMode: Text.WordWrap
            }
        }
    }
    ColumnLayout {
        Layout.fillWidth: true
        Layout.topMargin: Theme.gap
        spacing: 0
        Rectangle { Layout.fillWidth: true; implicitHeight: Theme.hairline; color: Theme.stroke }
        Disclosure {
            label: info ? info.pathTitle : ""
            summary: info ? info.pin : ""
            expanded: card.pathOpen
            Layout.fillWidth: true
            onToggled: card.pathOpen = !card.pathOpen
            ColumnLayout {
                spacing: Theme.gap * 1.5
                Repeater {
                    model: info ? info.path : []
                    delegate: RowLayout {
                        required property int index
                        required property string modelData
                        Layout.fillWidth: true
                        spacing: Theme.gap * 1.5
                        Text {
                            text: (index + 1) + "."
                            color: Theme.textFaint
                            font.pixelSize: Theme.body
                            Layout.alignment: Qt.AlignTop
                            Layout.preferredWidth: 24
                        }
                        Text {
                            Layout.fillWidth: true
                            text: modelData
                            textFormat: Text.RichText
                            color: Theme.text
                            font.pixelSize: Theme.body
                            wrapMode: Text.WordWrap
                        }
                    }
                }
            }
        }
    }
    Segmented {
        visible: !card.compact
        Layout.topMargin: Theme.gap
        options: (info ? info.drawings : []).map(d => ({ value: d.key, label: card.txt["circuit.drawing." + d.key] }))
        value: card.drawing
        onActivated: (value) => card.drawing = value
    }
    Image {
        visible: !card.compact && !!info
        Layout.fillWidth: true
        Layout.maximumWidth: 960
        Layout.preferredHeight: sourceSize.width > 0 ? width * sourceSize.height / sourceSize.width : 0
        source: info ? info.drawings.find(d => d.key === card.drawing).url : ""
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        smooth: true
    }
}
