import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import "../components"

// The face flow's view of backend.face. Enrolling fills a ring of segments in copper as head poses
// are captured (Apple Face ID); recognising runs a light around the ring (Genesis Face Connect).
// The camera sits in a circle, or a silhouette while there is no picture. The owner starts the
// flow (startFaceEnroll / startFaceSignIn) and reacts to retryRequested() and cancelled().
ColumnLayout {
    id: scan
    readonly property var txt: backend.strings
    readonly property var face: backend.face
    property string mode: "recognize"                  // "enroll" | "recognize"
    property real diameter: 320
    property color maskColor: Theme.bg                 // what the picture's corners are painted with
    property bool showRetry: true
    property string cancelText: txt["action.cancel"]
    signal retryRequested()
    signal cancelled()

    readonly property bool enrolling: mode === "enroll"

    // Enrolling, each new prompt is spoken (backend.speak plays those that have a voice), but not "hold still",
    // which comes and goes with every frame.
    property string lastSpoken: ""
    readonly property string enrolPrompt: enrolling && prompt !== "face.hold_still" ? prompt : ""
    onEnrolPromptChanged: {
        if (enrolPrompt === "" || enrolPrompt === lastSpoken) return
        lastSpoken = enrolPrompt
        backend.speak(enrolPrompt)
    }
    readonly property bool done: face.done === true
    readonly property bool failed: face.failed === true
    readonly property bool scanning: !done && !failed
    readonly property color resultColor: failed ? Theme.red : Theme.green

    // Ring geometry: the ticks sit on the outer edge, the picture inside them.
    readonly property int tickCount: 72
    readonly property real tickWidth: 2
    readonly property real tickMin: 6
    readonly property real tickMax: 14
    readonly property real tickInset: 2
    readonly property real tickRadius: diameter / 2 - tickInset - tickMax
    readonly property real previewSize: 2 * (tickRadius - tickMax - 10)
    readonly property real sweepTail: 150            // degrees of the light's trail
    readonly property int sweepMs: 1500
    readonly property int staggerMs: 14
    readonly property int pulseMs: 1100

    // Compass quadrant of the ring (0 up, 1 right, 2 down, 3 left) and the pose it collects.
    readonly property var quadrantPose: ["up", "right", "down", "left"]
    readonly property var promptPose: ({
        "turn_left": "left", "turn_right": "right", "look_up": "up", "look_down": "down", "look_straight": "front"
    })
    // Prompts that ask the user to fix something rather than to do the next step.
    readonly property var adjustPrompts: [
        "face.no_face", "face.too_far", "face.too_dark", "face.too_bright", "face.blurry",
        "face.too_angled", "face.hold_still", "face.look_straight"
    ]
    readonly property string prompt: face.prompt || ""
    readonly property string pose: promptPose[prompt.substring(prompt.lastIndexOf(".") + 1)] || ""
    readonly property string promptText: prompt !== "" ? (txt[prompt] || "") : scanning ? txt["face.starting"] : ""
    readonly property color promptColor: failed ? Theme.red : done ? Theme.green
                                         : adjustPrompts.indexOf(prompt) >= 0 ? Theme.amber : Theme.text
    readonly property var poseNames: ["front", "left", "right", "up", "down"]
    readonly property int posesDone: poseNames.filter(name => face.poses && face.poses[name] === true).length

    // The picture's rim is the "front" pose while enrolling.
    readonly property color edgeColor: !scanning ? resultColor
                                       : !enrolling ? Theme.strokeStrong
                                       : poseDone("front") ? Theme.accent
                                       : pose === "front" ? Theme.alpha(Theme.accent, pulse) : Theme.strokeStrong

    property real pulse: 0.4
    property real sweep: 0

    spacing: 14

    SequentialAnimation on pulse {
        running: scan.scanning && scan.visible
        loops: Animation.Infinite
        NumberAnimation { from: 0.35; to: 0.95; duration: scan.pulseMs; easing.type: Easing.InOutCubic }
        NumberAnimation { from: 0.95; to: 0.35; duration: scan.pulseMs; easing.type: Easing.InOutCubic }
    }
    NumberAnimation on sweep {
        running: scan.scanning && !scan.enrolling && scan.visible
        loops: Animation.Infinite
        from: 0; to: 360
        duration: scan.sweepMs
    }

    function poseDone(name) { return face.poses !== undefined && face.poses[name] === true }

    Item {
        id: dial
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: scan.diameter
        Layout.preferredHeight: scan.diameter

        // Picture, or a silhouette while there is none.
        Item {
            id: view
            anchors.centerIn: parent
            width: scan.previewSize; height: width

            Rectangle { anchors.fill: parent; color: Theme.bgRaised }
            Shape {
                id: silhouette
                width: 100; height: 100
                anchors.centerIn: parent
                scale: scan.previewSize / 100
                preferredRendererType: Shape.CurveRenderer
                opacity: image.status === Image.Ready ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }
                ShapePath {
                    strokeColor: "transparent"
                    fillColor: Theme.alpha(Theme.textFaint, 0.28)
                    PathSvg { path: "M50 21 a15 17 0 1 0 0.01 0 Z M16 100 C16 77 30 66 50 66 C70 66 84 77 84 100 Z" }
                }
            }
            Image {
                id: image
                anchors.fill: parent
                source: scan.face.frame > 0 ? "image://face/preview/" + scan.face.frame : ""
                cache: false
                fillMode: Image.PreserveAspectCrop
                asynchronous: false
                visible: status === Image.Ready
            }

            Rectangle {
                id: box
                readonly property real fit: image.implicitWidth > 0
                                           ? Math.max(view.width / image.implicitWidth, view.height / image.implicitHeight) : 0
                readonly property real offsetX: (view.width - image.implicitWidth * fit) / 2
                readonly property real offsetY: (view.height - image.implicitHeight * fit) / 2
                visible: image.status === Image.Ready && scan.face.box !== null && scan.face.box !== undefined && scan.scanning
                x: scan.face.box ? offsetX + scan.face.box.x * image.implicitWidth * fit : 0
                y: scan.face.box ? offsetY + scan.face.box.y * image.implicitHeight * fit : 0
                width: scan.face.box ? scan.face.box.w * image.implicitWidth * fit : 0
                height: scan.face.box ? scan.face.box.h * image.implicitHeight * fit : 0
                radius: Theme.radiusSmall
                color: "transparent"
                border.color: Theme.alpha(Theme.accent, 0.9)
                border.width: Theme.hairline
                Behavior on x { SmoothedAnimation { velocity: 600 } }
                Behavior on y { SmoothedAnimation { velocity: 600 } }
                Behavior on width { SmoothedAnimation { velocity: 600 } }
                Behavior on height { SmoothedAnimation { velocity: 600 } }
            }

            // Direction the user is asked to turn.
            Icon {
                readonly property var places: ({
                    "left": { x: 10, y: view.height / 2 - 18, path: Icons.chevronLeft },
                    "right": { x: view.width - 46, y: view.height / 2 - 18, path: Icons.chevronRight },
                    "up": { x: view.width / 2 - 18, y: 10, path: Icons.chevronUp },
                    "down": { x: view.width / 2 - 18, y: view.height - 46, path: Icons.chevronDown }
                })
                readonly property var place: places[scan.pose]
                visible: place !== undefined && scan.scanning
                x: place ? place.x : 0
                y: place ? place.y : 0
                path: place ? place.path : ""
                size: 36
                strokeWidth: 1.5
                color: Theme.text
                opacity: scan.pulse
            }

            Rectangle {
                anchors.fill: parent
                color: Theme.alpha(Theme.bg, 0.6)
                opacity: scan.scanning ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: Theme.slow } }
            }
        }

        // Covers the corners of the square picture so it reads as a circle.
        Shape {
            anchors.centerIn: view
            width: view.width; height: view.height
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                fillColor: scan.maskColor
                strokeColor: "transparent"
                fillRule: ShapePath.OddEvenFill
                PathRectangle { x: -2; y: -2; width: view.width + 4; height: view.height + 4 }
                PathAngleArc {
                    centerX: view.width / 2; centerY: view.height / 2
                    radiusX: view.width / 2; radiusY: view.height / 2
                    startAngle: 0; sweepAngle: 360
                }
            }
        }
        Rectangle {
            anchors.centerIn: view
            width: view.width; height: width
            radius: width / 2
            color: "transparent"
            border.width: Theme.hairline
            border.color: scan.edgeColor
            Behavior on border.color { ColorAnimation { duration: Theme.normal } }
        }

        Repeater {
            model: scan.tickCount
            delegate: RadialTick {
                id: tick
                required property int index
                angle: index * 360 / scan.tickCount
                readonly property int quadrant: Math.floor(((angle + 45) % 360) / 90)
                readonly property real inQuadrant: (angle + 45) % 90
                readonly property bool gap: scan.enrolling && inQuadrant === 0
                readonly property bool lit: scan.enrolling ? (scan.done || scan.failed || scan.poseDone(scan.quadrantPose[quadrant]))
                                                           : !scan.scanning
                // Lit by the pose being collected or by the sweeping light.
                readonly property real live: !scan.scanning ? 0
                                             : scan.enrolling ? (scan.quadrantPose[quadrant] === scan.pose ? scan.pulse : 0)
                                             : trailLevel(scan.sweep, scan.sweepTail)
                property real settled: lit ? 1 : 0
                level: Math.max(live, settled)
                baseRadius: scan.tickRadius
                thickness: scan.tickWidth
                shortLength: scan.tickMin
                longLength: scan.tickMax
                litColor: scan.scanning ? Theme.accent : scan.resultColor
                restColor: scan.scanning ? Theme.strokeStrong : scan.resultColor

                visible: !gap
                x: dial.width / 2; y: dial.height / 2
                Behavior on settled {
                    SequentialAnimation {
                        PauseAnimation { duration: tick.lit ? (scan.enrolling ? tick.inQuadrant / 5 : tick.index) * scan.staggerMs : 0 }
                        NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic }
                    }
                }
            }
        }

        Icon {
            anchors.centerIn: view
            path: scan.failed ? Icons.x : Icons.check
            size: 64
            strokeWidth: 1.5
            color: scan.resultColor
            opacity: scan.scanning ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: Theme.slow } }
        }
    }

    Text {
        id: promptLabel
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: scan.diameter + 40
        Layout.preferredHeight: Theme.heading * 2.4
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignTop
        text: scan.promptText
        color: scan.promptColor
        font.pixelSize: Theme.heading
        font.weight: Font.Light
        wrapMode: Text.WordWrap
        onTextChanged: fade.restart()
        NumberAnimation { id: fade; target: promptLabel; property: "opacity"; from: 0.2; to: 1; duration: Theme.normal }
        Behavior on color { ColorAnimation { duration: Theme.normal } }
    }

    Row {
        Layout.alignment: Qt.AlignHCenter
        visible: scan.enrolling
        spacing: 6
        Repeater {
            model: scan.poseNames
            delegate: Rectangle {
                required property string modelData
                width: 20; height: Theme.hairline * 2
                color: scan.poseDone(modelData) ? Theme.accent : Theme.strokeStrong
                Behavior on color { ColorAnimation { duration: Theme.normal } }
            }
        }
    }

    Text {
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: scan.diameter + 40
        visible: scan.failed && (scan.face.reasonKey || "") !== ""
        horizontalAlignment: Text.AlignHCenter
        text: scan.txt[scan.face.reasonKey || ""] || ""
        color: Theme.textFaint
        font.pixelSize: Theme.label
        wrapMode: Text.WordWrap
    }

    RowLayout {
        Layout.alignment: Qt.AlignHCenter
        spacing: 10
        AppButton {
            visible: scan.failed && scan.showRetry
            text: scan.txt["face.retry"]
            kind: "primary"
            iconPath: Icons.refreshCw
            onClicked: scan.retryRequested()
        }
        AppButton {
            visible: !scan.done
            text: scan.cancelText
            onClicked: { backend.stopFace(); scan.cancelled() }
        }
    }
}
