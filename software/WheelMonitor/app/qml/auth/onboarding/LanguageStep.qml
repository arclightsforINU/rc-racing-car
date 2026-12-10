import QtQuick
import QtQuick.Layouts
import "../../components"

StepPage {
    id: step
    title: txt["auth.ob.language.title"]
    subtitle: txt["auth.ob.language.body"]
    readonly property var languages: ["ko", "en"]

    ColumnLayout {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        spacing: 0
        Repeater {
            model: step.languages
            delegate: OptionRow {
                required property string modelData
                Layout.fillWidth: true
                text: step.txt["auth.lang." + modelData]
                titleSize: Theme.title
                selected: backend.settings.language === modelData
                onClicked: backend.setSetting("language", modelData)
            }
        }
    }
}
