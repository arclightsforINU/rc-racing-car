import QtQuick
import QtQuick.Layouts
import "../../components"

StepPage {
    id: step
    nextText: txt["auth.ob.welcome.start"]
    canBack: false

    ColumnLayout {
        anchors.centerIn: parent
        width: parent.width
        spacing: Theme.gap * 2

        Text {
            Layout.alignment: Qt.AlignHCenter
            text: step.txt["app.name"]
            color: Theme.text
            font.pixelSize: Theme.display
            font.weight: Theme.weightDisplay
        }
        TwoLines { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: Theme.gap; Layout.bottomMargin: Theme.gap }
        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: step.txt["auth.ob.welcome.tagline"]
            color: Theme.textDim
            font.pixelSize: Theme.heading
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: step.txt["auth.ob.welcome.body"]
            color: Theme.textFaint
            font.pixelSize: Theme.body
            wrapMode: Text.WordWrap
        }
    }
}
