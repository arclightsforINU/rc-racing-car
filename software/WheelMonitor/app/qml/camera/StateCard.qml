import QtQuick
import QtQuick.Layouts
import "../components"

// Everything the picture is not: the camera is off, connecting, lost, unreachable, or the replayed
// run has no video. A title, the reason in plain words, and what the person can do about it.
EmptyState {
    id: card
    readonly property var txt: backend.strings
    property var cam: ({})

    // state -> what to show. body/reason/address are optional; wifi adds the join help; turnOn the switch button.
    readonly property var states: ({
        off: { title: "camera.off.title", body: "camera.off.body", turnOn: true },
        connecting: { title: "camera.connecting.title", address: true, wifi: true },
        lost: { title: "camera.lost.title", body: "camera.lost.body", reason: true, wifi: true },
        error: { title: "camera.error.title", reason: true, wifi: true },
        noVideo: { title: "camera.noVideo.title", body: "camera.noVideo.body" }
    })
    readonly property var look: states[cam.state] || ({ title: "" })
    // The camera's own words (a refused connection, an HTTP answer, "camera init failed").
    readonly property bool hasReason: look.reason === true && cam.error !== ""
    readonly property var lines: [
        look.body ? txt[look.body] : "",
        look.address === true ? txt["camera.address"] + "   " + cam.host : "",
        hasReason ? txt["camera.reason"] + "   " + cam.error : ""
    ]

    title: txt[look.title] || ""
    body: lines.filter(line => line !== "").join("\n")

    AppButton {
        visible: card.look.turnOn === true
        kind: "primary"
        text: card.txt["camera.off.action"]
        onClicked: backend.setSetting("camera", true)
    }
    WifiJoin {
        Layout.fillWidth: true
        Layout.preferredWidth: card.maxWidth
        visible: card.look.wifi === true
        cam: card.cam
    }
}
