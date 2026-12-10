import QtQuick
import QtQuick.Layouts

// One thing that blocks driving: a dot, what it is, and the fix in the tone of its state.
Item {
    id: row
    property string tone: "warn"
    property string title
    property string value
    property string detail

    implicitHeight: Math.max(Theme.touch + Theme.gap, text.implicitHeight + Theme.gap * 3)

    RowLayout {
        anchors.fill: parent
        spacing: Theme.gap * 3
        StatusDot { tone: row.tone; Layout.alignment: Qt.AlignTop; Layout.topMargin: Theme.gap * 2 + 3 }
        ColumnLayout {
            id: text
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
            spacing: 2
            Text {
                text: row.title
                color: Theme.text
                font.pixelSize: Theme.body
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
            Text {
                text: row.detail
                color: Tone.color(row.tone)
                font.pixelSize: Theme.label + 1
                wrapMode: Text.WordWrap
                maximumLineCount: 3
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }
        Text {
            visible: row.value !== ""
            text: row.value
            color: Theme.textDim
            font.pixelSize: Theme.label + 1
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignRight
            Layout.maximumWidth: 220
            Layout.alignment: Qt.AlignVCenter
        }
    }
}
