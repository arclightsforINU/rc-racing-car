import QtQuick
import QtQuick.Layouts
import "../components"

// One serial frame as hex, each byte group coloured by its field kind and named underneath.
// Without a frame the groups show "--" so the layout stays put.
RowLayout {
    id: view
    property string title
    property string info
    property var fields: []
    property string hex
    signal copyRequested()

    readonly property var bytes: hex === "" ? [] : hex.split(" ")
    // Start index of each field within the frame.
    readonly property var offsets: fields.map((f, i) => fields.slice(0, i).reduce((sum, g) => sum + g.size, 0))
    readonly property int titleWidth: 150
    // Wide enough for the 24-byte status frame on one line at the larger size.
    readonly property int wideWidth: 960
    readonly property int hexSize: width >= wideWidth ? Theme.body : Theme.label + 1

    spacing: Theme.gap * 2

    ColumnLayout {
        Layout.preferredWidth: view.titleWidth
        Layout.alignment: Qt.AlignTop
        spacing: 2
        Caption { text: view.title; Layout.fillWidth: true }
        Text {
            text: view.info
            color: Theme.textFaint
            font.pixelSize: Theme.caption
            Layout.fillWidth: true
            elide: Text.ElideRight
        }
    }

    Flow {
        Layout.fillWidth: true
        Layout.preferredHeight: childrenRect.height
        spacing: Theme.gap * 2
        Repeater {
            model: view.fields
            delegate: Item {
                id: cell
                required property var modelData
                required property int index
                readonly property color tone: view.hex === "" ? Theme.textFaint : DiagColors.kinds[modelData.kind]
                width: Math.max(hexText.implicitWidth, fieldName.implicitWidth)
                height: hexText.implicitHeight + 7 + fieldName.implicitHeight
                Text {
                    id: hexText
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: view.bytes.length ? view.bytes.slice(view.offsets[cell.index], view.offsets[cell.index] + cell.modelData.size).join(" ")
                                            : Array(cell.modelData.size).fill(Fmt.none).join(" ")
                    color: cell.tone
                    font.family: Theme.mono
                    font.pixelSize: view.hexSize
                }
                Rectangle {
                    y: hexText.implicitHeight + 2
                    width: parent.width
                    height: Theme.hairline
                    color: Theme.alpha(cell.tone, view.hex === "" ? 0.35 : 0.7)
                }
                Text {
                    id: fieldName
                    y: hexText.implicitHeight + 7
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: backend.strings["diag.field." + cell.modelData.key]
                    color: Theme.textFaint
                    font.pixelSize: Theme.caption
                }
            }
        }
    }

    IconButton {
        iconPath: Icons.copy
        diameter: 32
        enabled: view.hex !== ""
        opacity: enabled ? 1 : 0.38
        Layout.alignment: Qt.AlignTop
        onClicked: view.copyRequested()
    }
}
