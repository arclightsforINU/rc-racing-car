import QtQuick
import QtQuick.Layouts
import "../components"
import "../diagnostics"

// Can I drive? One large ExtraLight word, the reason in one line, the two lines mark, and the button.
RowLayout {
    id: line
    required property var checks
    // The self-check is a different list from these rows; a problem there is one tap from here.
    readonly property int selfCheckProblems: Health.problems.length
    signal connectRequested()
    signal disconnectRequested()

    readonly property var txt: backend.strings
    readonly property bool running: backend.link.running
    readonly property string tone: checks.state === "ready" ? "ok" : checks.worst
    readonly property int blockers: checks.blockers.length

    readonly property string reason: {
        if (checks.state === "driving") return txt["gear." + backend.car.gear] + ", " + Fmt.num(backend.car.output) + " " + txt["unit.pct"]
        if (checks.state === "ready") return txt["connect.state.readyBody"]
        if (blockers > 0) return txt["connect.state.toFix"] + " " + blockers
        return checks.firstUnmet.detail
    }

    spacing: Theme.gap * 4

    ColumnLayout {
        Layout.fillWidth: true
        spacing: Theme.gap
        Text {
            text: line.txt["connect.state." + line.checks.state]
            color: Theme.text
            font.pixelSize: Theme.display
            font.weight: Theme.weightDisplay
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: Theme.title
            Layout.fillWidth: true
        }
        TwoLines { Layout.topMargin: Theme.gap }
        RowLayout {
            spacing: Theme.gap * 1.5
            Layout.topMargin: Theme.gap
            StatusDot { tone: line.tone }
            Text {
                text: line.reason
                color: Tone.loud(line.tone) ? Tone.color(line.tone) : Theme.textDim
                font.pixelSize: Theme.body
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }
        Text {
            visible: line.selfCheckProblems > 0
            text: line.txt["connect.selfcheck"].replace("%1", line.selfCheckProblems)
            color: Theme.amber
            font.pixelSize: Theme.label + 1
            Layout.topMargin: Theme.gap / 2
            Layout.fillWidth: true
            elide: Text.ElideRight
            HoverHandler { cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: app.navigate("diagnostics") }
        }
    }

    AppButton {
        Layout.preferredWidth: 220
        Layout.preferredHeight: 56
        Layout.alignment: Qt.AlignVCenter
        kind: line.running ? "secondary" : "primary"
        text: line.txt[line.running ? "action.disconnect" : "action.connect"]
        enabled: line.running || backend.settings.port !== ""
        onClicked: line.running ? line.disconnectRequested() : line.connectRequested()
    }
}
