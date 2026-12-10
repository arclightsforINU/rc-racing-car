import QtQuick
import QtQuick.Layouts
import "../components"

// First-run setup: one question per step, a hairline progress and nothing else. Everything is
// collected before the account is created: the account call signs the new admin in, and the gate
// would hide this screen as soon as somebody is signed in. The steps after it (face, done) need
// the account, so the gate keeps this screen while holdGate is true.
Item {
    id: wizard
    readonly property var txt: backend.strings

    readonly property var steps: [
        "onboarding/WelcomeStep.qml", "onboarding/LanguageStep.qml", "onboarding/ThemeStep.qml",
        "onboarding/WheelStep.qml", "onboarding/CarStep.qml", "onboarding/NameStep.qml",
        "onboarding/ColorStep.qml", "onboarding/PinStep.qml", "onboarding/FaceStep.qml",
        "onboarding/DoneStep.qml"
    ]
    readonly property int nameStep: 5
    readonly property int faceStep: 8

    property int step: 0
    property int direction: 1
    property string name: ""
    property int colorIndex: 0
    property string pin: ""
    property string userId: ""
    property string error: ""
    property bool finished: false
    property bool committing: false
    readonly property bool holdGate: committing || (userId !== "" && !finished)
    readonly property Item page: stage.item

    readonly property real blockWidth: 640
    readonly property int slideDistance: 24
    readonly property int segmentGap: 6

    function goTo(index, towards) {
        direction = towards
        step = index
    }
    function advance() { goTo(step + 1, 1) }
    function back() { goTo(step - 1, -1) }
    function finish() { finished = true }

    function commit() {
        committing = true
        var result = backend.addUser(name.trim(), "admin", colorIndex, pin)
        if (result.ok) userId = result.id
        committing = false
        if (!result.ok) {
            error = result.error
            goTo(nameStep, -1)
            return
        }
        goTo(faceStep, 1)
    }

    onStepChanged: stage.setSource(steps[step], { wizard: wizard })
    Component.onCompleted: stage.setSource(steps[step], { wizard: wizard })

    Rectangle { anchors.fill: parent; color: Theme.bg }

    Item {
        id: block
        anchors { top: parent.top; bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; topMargin: Theme.margin; bottomMargin: Theme.margin }
        width: Math.min(wizard.blockWidth, wizard.width - 2 * Theme.margin)

        ColumnLayout {
            id: progress
            anchors { left: parent.left; right: parent.right; top: parent.top }
            spacing: Theme.gap

            RowLayout {
                Layout.fillWidth: true
                Caption { text: wizard.txt["app.name"]; Layout.fillWidth: true }
                Text {
                    text: wizard.txt["auth.ob.step"].replace("%1", wizard.step + 1).replace("%2", wizard.steps.length)
                    color: Theme.textFaint
                    font.pixelSize: Theme.label
                    font.features: { "tnum": 1 }
                }
            }
            Row {
                spacing: wizard.segmentGap
                Layout.preferredHeight: 2 * Theme.hairline + Theme.lineGap
                Repeater {
                    model: wizard.steps.length
                    delegate: Item {
                        required property int index
                        width: (block.width - (wizard.steps.length - 1) * wizard.segmentGap) / wizard.steps.length
                        height: parent.height
                        Rectangle {
                            visible: index !== wizard.step
                            width: parent.width; height: Theme.hairline
                            color: index < wizard.step ? Theme.accent : Theme.stroke
                        }
                        TwoLines { visible: index === wizard.step; width: parent.width }
                    }
                }
            }
        }

        Loader {
            id: stage
            anchors { left: parent.left; right: parent.right; top: progress.bottom; bottom: nav.top; topMargin: Theme.margin * 2; bottomMargin: Theme.margin }
            onLoaded: slide.restart()
            ParallelAnimation {
                id: slide
                NumberAnimation { target: stage.item; property: "opacity"; from: 0; to: 1; duration: Theme.normal; easing.type: Easing.InOutCubic }
                NumberAnimation { target: stage.item; property: "x"; from: wizard.direction * wizard.slideDistance; to: 0; duration: Theme.normal; easing.type: Easing.InOutCubic }
            }
        }

        RowLayout {
            id: nav
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: Theme.touch
            spacing: Theme.gap
            AppButton {
                visible: wizard.page !== null && wizard.page.canBack
                text: wizard.txt["auth.ob.back"]
                iconPath: Icons.arrowLeft
                kind: "ghost"
                onClicked: wizard.back()
            }
            Item { Layout.fillWidth: true }
            AppButton {
                visible: wizard.page !== null && wizard.page.skippable
                text: wizard.txt["auth.ob.skip"]
                kind: "ghost"
                onClicked: wizard.advance()
            }
            AppButton {
                visible: wizard.page !== null && wizard.page.hasNext
                enabled: wizard.page !== null && wizard.page.canNext
                text: wizard.page ? wizard.page.nextText : ""
                kind: "primary"
                onClicked: wizard.page.activate()
            }
        }
    }
}
