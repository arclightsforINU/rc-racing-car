import QtQuick
import QtQuick.Layouts
import "../components"
import "../drive"

// Instrument cluster: the car's twin is the hero; the power meter with the gears and the info slot (time left, this
// trip, distances around the car) sit quietly beside it, and the warning-lamp row below shows only what is lit. In
// reverse the twin zooms to the tail and the sonar distance becomes the display value (park assist). The stage 2
// camera shows as a small picture under the info slot.
Item {
    id: screen
    readonly property var txt: backend.strings
    readonly property var car: backend.car
    readonly property bool present: car.present === true
    readonly property bool parkAssist: present && car.gear === "R"

    readonly property int sideWidth: Math.max(280, Math.min(400, width * 0.24))
    // The dials flank the car closely, as a cluster's do: the centre column takes centreShare of the width, and what
    // is left goes to the outer margins, in whole pixels, as text is drawn on them and the columns' marks line up with it.
    readonly property real centreShare: 0.38
    readonly property real sideInset: Math.round(Math.max(Theme.margin, (width - 2 * sideWidth - width * centreShare) / 2))
    readonly property int bottomBarHeight: 64
    readonly property int bottomMargin: 16
    readonly property int stopCm: CarGeometry.rearStopCm

    readonly property int infoView: window.driveInfoStep % rightPanel.viewCount

    readonly property var cam: backend.camera
    readonly property bool cameraLive: cam.enabled === true && cam.state === "live"
    readonly property bool wheelPresent: backend.wheel.present === true

    // Ignition on: the meter sweeps up and back and every telltale lights, as on a production cluster.
    readonly property int checkHoldMs: 550
    readonly property int checkSettleMs: 450
    property bool lampCheck: false
    property real checkPct: 0
    readonly property bool ignition: car.ignition === true
    onIgnitionChanged: if (ignition) lampCheckSequence.restart()
    SequentialAnimation {
        id: lampCheckSequence
        ScriptAction { script: { screen.checkPct = meter.maxPct; screen.lampCheck = true } }
        PauseAnimation { duration: screen.checkHoldMs }
        ScriptAction { script: screen.checkPct = 0 }
        PauseAnimation { duration: screen.checkSettleMs }
        ScriptAction { script: screen.lampCheck = false }
    }

    // The car reports why its output is held below the gear cap; the gear cap and a parked car need no reason.
    readonly property var unremarkableLimits: ["", "gear", "park", "not_reported"]
    readonly property bool limited: present && unremarkableLimits.indexOf(car.limit) < 0

    readonly property bool rearClose: present && car.rearCm !== null && car.rearCm !== undefined && car.rearCm <= Zones.rangeCm
    readonly property int rearZone: Zones.index(car.rearCm)

    // Under the run-time meter, level with the pedals: the rear distance, its line filling as an obstacle comes from
    // the sonar's range to where the car stops reversing, and the link, the share of the car's status frames that
    // arrive. Under them the stage 2 sensors, when the car has them.
    readonly property var rearCm: present && car.rearCm !== undefined ? car.rearCm : null
    readonly property var lines: [
        { key: "drive.rear", pct: rearCm === null ? null : 100 * Math.max(0, Math.min(1, (Zones.rangeCm - rearCm) / (Zones.rangeCm - stopCm))),
          text: Fmt.num(rearCm), unit: "unit.cm", tone: Zones.color(rearCm, Theme.accent),
          valueTone: rearZone >= 0 && rearZone < 2 ? Zones.colors[rearZone] : Theme.text },
        { key: "drive.link", pct: backend.link.quality, text: Fmt.num(backend.link.rxHz), unit: "unit.hz",
          tone: Theme.accent, valueTone: Theme.text }
    ]
    readonly property var facts: [
        { key: "drive.speed", shown: present && car.speedCmS !== null && car.speedCmS !== undefined, text: Fmt.num(car.speedCmS), unit: "unit.cmS", tone: Theme.text },
        { key: "drive.front", shown: present && car.frontCm !== null && car.frontCm !== undefined, text: Fmt.num(car.frontCm), unit: "unit.cm", tone: Theme.text },
        { key: "drive.battery", shown: present && car.batteryMv !== null && car.batteryMv !== undefined, text: Fmt.volts(car.batteryMv), unit: "unit.v", tone: Theme.text }
    ]

    // ---------------- centre: twin ----------------
    Item {
        id: hero
        anchors { left: leftPanel.right; right: rightPanel.left; top: parent.top; bottom: steering.top; leftMargin: Theme.margin; rightMargin: Theme.margin; bottomMargin: Theme.gap * 2 }
        // Shapes wholly outside a plain clip are still drawn (Qt 6.12), so the twin is clipped by rendering the hero to a texture.
        layer.enabled: true

        property real zoom: screen.parkAssist ? 1 : 0
        Behavior on zoom { NumberAnimation { duration: Theme.slow; easing.type: Easing.InOutCubic } }

        readonly property real topPad: 12
        readonly property real parkReadoutHeight: 176
        readonly property real viewBottomG: CarGeometry.sonarFaceG + CarGeometry.sonarRadius(Zones.rangeCm) + 12
        readonly property real driveTopG: CarGeometry.noseG - 130
        readonly property real parkTopG: CarGeometry.seams[4][0] + 58     // the view's top edge falls on a skin seam
        readonly property real viewWidth: 250
        // Driving, the car is drawn at driveFill of the size the room allows, so it does not crowd the dials, and the
        // height it leaves is split above and below it; the park view fills the room.
        readonly property real driveFill: 0.85
        readonly property real viewHeight: height - topPad - 8
        readonly property real driveScale: driveFill * Math.min(viewHeight / (viewBottomG - driveTopG), width / viewWidth)
        readonly property real driveSlack: viewHeight - driveScale * (viewBottomG - driveTopG)
        readonly property real parkScale: Math.min((height - topPad - parkReadoutHeight) / (viewBottomG - parkTopG), width / viewWidth)
        readonly property real worldScale: driveScale + (parkScale - driveScale) * zoom
        readonly property real worldTopG: driveTopG + (parkTopG - driveTopG) * zoom

        // Moving, the car sits back from the way it goes, as a car's own driving view does: lower when driving
        // forward, leaving road ahead (and room for the headlights), higher when reversing. Stage 1 reports no
        // speed, so the output's sign says which way the car goes.
        readonly property real leadG: 70
        property real lead: screen.present ? -Math.sign(screen.car.output || 0) * leadG : 0
        Behavior on lead { SmoothedAnimation { velocity: 160 } }

        Item {
            id: world
            x: hero.width / 2
            y: hero.topPad + (1 - hero.zoom) * hero.driveSlack / 2 - (hero.worldTopG + hero.lead) * hero.worldScale
            scale: hero.worldScale
            transformOrigin: Item.TopLeft

            RearSonar {
                rearCm: screen.present ? screen.car.rearCm : null
                opacity: screen.parkAssist || screen.rearClose ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            }
            CarTwin { car: screen.car }
        }

        // The park-assist display value, under the sonar arcs.
        Column {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 8 }
            opacity: hero.zoom
            visible: opacity > 0
            spacing: Theme.gap
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: screen.txt["drive.rear"]
                color: Theme.textFaint
                font.pixelSize: Theme.label
                font.weight: Theme.weightLabel
                font.letterSpacing: Theme.labelSpacing
                font.capitalization: Font.AllUppercase
            }
            CentredReading {
                anchors.horizontalCenter: parent.horizontalCenter
                text: Fmt.num(screen.car.rearCm)
                numberColor: screen.rearZone < 0 ? Theme.textFaint : Zones.colors[screen.rearZone]
                Behavior on numberColor { ColorAnimation { duration: Theme.normal } }
                numberSize: Theme.displayXL
                unit: screen.rearZone >= 0 ? screen.txt["unit.cm"] : ""
                unitHangs: true
                unitSize: Theme.heading
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: screen.txt["drive.rear.stop"] + " " + screen.stopCm + " " + screen.txt["unit.cm"]
                color: Theme.textFaint
                font.pixelSize: Theme.label
                font.weight: Theme.weightLabel
                font.letterSpacing: Theme.labelSpacing
            }
        }
    }

    // ---------------- centre, under the twin: the steering the car applies and the wheel's own input ----------------
    Item {
        id: steering
        anchors { left: leftPanel.right; right: rightPanel.left; bottom: bar.top; leftMargin: Theme.margin; rightMargin: Theme.margin; bottomMargin: Theme.margin }
        height: steeringBody.implicitHeight
        opacity: screen.present ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }

        ColumnLayout {
            id: steeringBody
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(parent.width, 360)
            spacing: Theme.gap
            RowLayout {
                Layout.fillWidth: true
                Caption { text: screen.txt["car.drive.steering"]; Layout.fillWidth: true }
                Text {
                    text: Fmt.steering(screen.car.steering, screen.txt)
                    color: Theme.textDim
                    font.pixelSize: Theme.body
                    font.features: { "tnum": 1 }
                }
            }
            BipolarBar {
                Layout.fillWidth: true
                value: screen.car.steering
                markAt: screen.wheelPresent ? backend.wheel.steeringPct : NaN
                markTone: Theme.textDim
            }
        }
    }

    // The twin is dimmed with a veil, not with opacity: a semi-transparent item inside the hero's texture renders black.
    Rectangle {
        anchors.fill: hero
        color: Theme.alpha(Theme.bg, 0.72)
        opacity: screen.present ? 0 : 1
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
    }

    OfflineCard {
        anchors.centerIn: hero
        opacity: screen.present ? 0 : 1
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        onOpenConnect: app.navigate("connect")
    }

    // ---------------- left: power and gear ----------------
    Panel {
        id: leftPanel
        anchors { left: parent.left; top: parent.top; leftMargin: screen.sideInset; topMargin: Theme.margin; bottom: bar.top; bottomMargin: Theme.margin }
        width: screen.sideWidth
        title: screen.txt["drive.power"]
        opacity: screen.present ? 1 : 0.5
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }

        Item {
            id: powerBody
            Layout.fillWidth: true
            Layout.preferredHeight: leftPanel.height - leftPanel.padding - parent.y
            readonly property int gearHeight: 80
            readonly property int limitHeight: 24

            Item {
                id: gaugeArea
                anchors { left: parent.left; right: parent.right; top: parent.top; bottom: gear.top; bottomMargin: Theme.gap * 2 }
                Column {
                    id: gaugeColumn
                    anchors.centerIn: parent
                    width: parent.width
                    spacing: Theme.gap
                    PowerMeter {
                        id: meter
                        width: parent.width
                        height: Math.min(width * heightRatio, gaugeArea.height - underMeter.height - Theme.gap)
                        value: screen.lampCheck ? screen.checkPct : (screen.present ? screen.car.output : 0)
                        output: screen.present ? screen.car.output : null
                        present: screen.present
                        capPct: screen.present ? screen.car.capPct : null
                        gearCapPct: screen.present ? screen.car.gearCapPct : null
                        maxOutputPct: screen.present ? screen.car.maxOutputPct : null
                        reverse: screen.car.gear === "R"
                    }
                    // Under the meter: why the output is held, and what the driver presses.
                    ColumnLayout {
                        id: underMeter
                        width: parent.width
                        spacing: Theme.gap
                        RowLayout {
                            Layout.alignment: Qt.AlignHCenter
                            Layout.preferredHeight: powerBody.limitHeight
                            visible: screen.limited
                            spacing: Theme.gap
                            Rectangle { Layout.preferredWidth: 6; Layout.preferredHeight: 6; radius: 3; color: Theme.amber }
                            Text {
                                text: screen.txt["limit." + screen.car.limit]
                                color: Theme.amber
                                font.pixelSize: Theme.body
                            }
                        }
                        Item { visible: !screen.limited; Layout.preferredHeight: powerBody.limitHeight }
                        BarLine {
                            Layout.fillWidth: true
                            visible: screen.wheelPresent
                            label: screen.txt["drive.pedal.accel"]
                            pct: backend.wheel.accelPct
                            value: Fmt.num(backend.wheel.accelPct)
                            unit: screen.txt["unit.pct"]
                        }
                        BarLine {
                            Layout.fillWidth: true
                            visible: screen.wheelPresent
                            label: screen.txt["drive.pedal.brake"]
                            pct: backend.wheel.brakePct
                            value: Fmt.num(backend.wheel.brakePct)
                            unit: screen.txt["unit.pct"]
                        }
                    }
                }
            }
            GearStrip {
                id: gear
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                height: powerBody.gearHeight
                gear: screen.present ? screen.car.gear : ""
            }
        }
    }

    // ---------------- right: info slot, and the camera picture under it ----------------
    InfoSlot {
        id: rightPanel
        objectName: "driveInfo"
        anchors { right: parent.right; top: parent.top; bottom: bar.top; rightMargin: screen.sideInset; topMargin: Theme.margin; bottomMargin: Theme.margin + cameraPicture.reserve }
        width: screen.sideWidth
        view: screen.infoView
        present: screen.present
        car: screen.car
        trip: backend.trip
        lines: screen.present ? screen.lines : []
        facts: screen.facts
        gaugeCentreY: gaugeColumn.y + meter.cy
        gaugeRadius: meter.radius
        // The pedal lines start under the limit row, which keeps its height while it is empty.
        factsY: gaugeColumn.y + underMeter.y + powerBody.limitHeight + underMeter.spacing
        onAdvance: window.stepDriveInfo()
    }

    // Stage 2: the car camera while it is live; a tap opens the Camera page.
    CameraPicture {
        id: cameraPicture
        anchors { right: rightPanel.right; bottom: bar.top; bottomMargin: Theme.margin }
        width: screen.sideWidth
        cam: screen.cam
        shown: screen.cameraLive
        onOpened: app.navigate("camera")
    }

    // ---------------- bottom: lit telltales and the hint ----------------
    TelltaleBar {
        id: bar
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: Theme.margin; rightMargin: Theme.margin; bottomMargin: screen.bottomMargin }
        height: screen.bottomBarHeight
        car: screen.car
        lampCheck: screen.lampCheck
    }
}
