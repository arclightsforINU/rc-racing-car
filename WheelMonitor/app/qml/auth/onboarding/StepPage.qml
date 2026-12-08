import QtQuick
import QtQuick.Layouts
import "../../components"

// The frame every onboarding step shares: one question, a line of help under it, and the answer.
// The wizard reads canNext, hasNext, skippable, canBack and nextText, and calls activate() for
// the primary button.
Item {
    id: page
    readonly property var txt: backend.strings
    property var wizard
    property string title
    property string subtitle
    property bool showSubtitle: true
    property bool hasNext: true
    property bool canNext: true
    property bool skippable: false
    property bool canBack: true
    property string nextText: txt["auth.ob.next"]
    default property alias content: slot.data

    function activate() { wizard.advance() }

    ColumnLayout {
        anchors.fill: parent
        spacing: Theme.gap

        Text {
            Layout.fillWidth: true
            visible: page.title !== ""
            text: page.title
            color: Theme.text
            font.pixelSize: Theme.title
            font.weight: Font.Light
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true
            visible: page.showSubtitle && page.subtitle !== ""
            text: page.subtitle
            color: Theme.textDim
            font.pixelSize: Theme.body
            wrapMode: Text.WordWrap
        }
        Item { visible: page.title !== ""; Layout.preferredHeight: Theme.margin }
        Item { id: slot; Layout.fillWidth: true; Layout.fillHeight: true }
    }
}
