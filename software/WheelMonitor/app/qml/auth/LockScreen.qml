import QtQuick
import QtQuick.Layouts
import "../components"

// Who is driving: the clock and one monogram per profile plus a guest. A profile opens its
// sign-in: face recognition when the user has enrolled a face and the camera is available, else
// the PIN pad. A signed-in user is greeted by name for a moment before the gate opens; a guest
// is not. Guests and signed-out users send neutral controls, so the car does not move.
Item {
    id: lock
    readonly property var txt: backend.strings
    readonly property var users: backend.session.users
    readonly property var entries: users.concat([{ id: "", guest: true }])
    property var selected: null                        // the user whose sign-in is open
    property bool faceMode: false
    property bool checkingPin: false
    property bool greeting: false
    property string greetedName: ""
    property int greetedColor: 0
    property int cursor: 0                             // wheel focus on the profiles
    property bool cursorShown: false
    property date now: new Date()
    property var lockedUntil: ({})                     // user id -> ms since epoch
    property int lockedForS: 0
    readonly property bool locked: lockedForS > 0
    readonly property bool signedIn: backend.session.active === true
    // The gate reads this: sign-in makes the session active, which would unload this screen
    // before the greeting.
    readonly property bool holdGate: checkingPin || faceMode || greeting
    readonly property bool faceReady: selected !== null && selected.hasFace && backend.face.available === true
    readonly property int keyCompact: 52
    readonly property int keyRegular: 64
    readonly property int compactHeight: 760
    readonly property int tileWidth: 160
    readonly property int tileGap: 24
    readonly property int sideMargin: 48
    readonly property int greetingHoldMs: 1000         // fade in + hold + fade out is about 1.5 s
    // First row whose `when` holds. The car is only information here: inputs keep their meaning.
    readonly property var carLines: [
        { when: () => backend.link.running !== true, text: () => txt["status.notConnected"], color: () => Theme.textFaint },
        { when: () => backend.link.noResponse === true, text: () => txt["status.carSilent"], color: () => Theme.red },
        { when: () => backend.car.present === true, color: () => Theme.textDim,
          text: () => txt["status.car"] + " \u00B7 " + txt["gear." + backend.car.gear] + " \u00B7 "
                      + txt["drive.status.ignition"] + " " + txt["car.state." + (backend.car.ignition ? "on" : "off")] }
    ]
    readonly property var carLine: carLines.find(line => line.when()) || null

    Timer { interval: 1000; running: true; repeat: true; onTriggered: lock.now = new Date() }
    Timer { interval: 250; running: lock.locked; repeat: true; onTriggered: lock.refreshLock() }

    function choose(entry) {
        if (entry.guest) {
            backend.signInGuest()
            return
        }
        Feedback.select()
        open(entry)
    }

    // Opens a profile's sign-in without a sound of its own: the caller's action has one.
    function openProfile(id) {
        var entry = entries.find(e => e.id === id)
        if (entry) open(entry)
    }

    function open(entry) {
        selected = entry
        pad.clear()
        pad.status = txt["auth.lock.enterPin"]
        pad.statusColor = Theme.textDim
        refreshLock()
        faceMode = faceReady
        if (faceMode) backend.startFaceSignIn()
    }

    function back() {
        if (faceMode) backend.stopFace()
        faceMode = false
        selected = null
    }

    function useFace() {
        faceMode = true
        backend.startFaceSignIn()
    }

    function startLock(userId, seconds) {
        lockedUntil[userId] = Date.now() + seconds * 1000
        refreshLock()
    }

    function refreshLock() {
        var until = selected ? lockedUntil[selected.id] || 0 : 0
        lockedForS = Math.max(0, Math.ceil((until - Date.now()) / 1000))
        if (locked) {
            pad.status = txt["auth.lock.locked"].replace("%1", lockedForS)
            pad.statusColor = Theme.red
        }
    }
    onLockedChanged: if (!locked) pad.status = ""

    function submit(pin) {
        checkingPin = true
        var result = backend.signInPin(selected.id, pin)
        checkingPin = false
        if (result.ok) return
        if (result.error !== "") {
            pad.fail(result.error)
            return
        }
        var text = txt["auth.lock.wrongPin"]
        if (result.attemptsLeft > 0) text += " · " + txt["auth.lock.attemptsLeft"].replace("%1", result.attemptsLeft)
        pad.fail(text)
        if (result.lockedForS > 0) startLock(selected.id, result.lockedForS)
    }

    function greet() {
        var user = backend.session.user
        if (!user || greeting) return
        greetedName = user.name
        greetedColor = user.color
        greeting = true
        greeter.forceActiveFocus()
        arrive.restart()
    }

    function skipGreeting() {
        arrive.stop()
        leave.restart()
    }

    onSignedInChanged: if (signedIn) greet()
    Component.onCompleted: if (signedIn) greet()
    Component.onDestruction: if (faceMode) backend.stopFace()

    Shortcut { sequence: "Escape"; enabled: lock.selected !== null && !lock.greeting; onActivated: lock.back() }

    WheelKeys {
        enabled: lock.selected === null && !lock.greeting
        onMoved: (dx, dy) => {
            lock.cursorShown = true
            lock.cursor = Math.max(0, Math.min(lock.entries.length - 1, lock.cursor + dx))
        }
        onPressed: { lock.cursorShown = true; lock.choose(lock.entries[lock.cursor]) }
    }

    Rectangle { anchors.fill: parent; color: Theme.bg }

    // ---------- profile picker ----------
    Item {
        id: picker
        anchors.fill: parent
        opacity: lock.selected === null ? 1 : 0
        visible: opacity > 0
        enabled: lock.selected === null
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }

        ColumnLayout {
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -Theme.margin
            spacing: 0

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: Qt.formatTime(lock.now, "HH:mm")
                color: Theme.text
                font.pixelSize: Theme.displayXL
                font.weight: Theme.weightDisplay
                font.features: { "tnum": 1 }
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: lock.now.toLocaleDateString(Qt.locale(lock.txt["status.locale"]), lock.txt["status.dateFormat"])
                color: Theme.textDim
                font.pixelSize: Theme.heading
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: Theme.gap
                Layout.preferredHeight: lineMetrics.height
                text: lock.carLine ? lock.carLine.text() : ""
                color: lock.carLine ? lock.carLine.color() : Theme.textDim
                font.pixelSize: Theme.body
                FontMetrics { id: lineMetrics; font.pixelSize: Theme.body }
            }
            TwoLines {
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: Theme.margin + Theme.gap
                Layout.bottomMargin: Theme.margin + Theme.gap
            }
            Flow {
                id: tiles
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: Math.min(lock.width - 2 * lock.sideMargin,
                                                lock.entries.length * (lock.tileWidth + lock.tileGap) - lock.tileGap)
                spacing: lock.tileGap
                Repeater {
                    model: lock.entries
                    delegate: ProfileTile {
                        required property var modelData
                        required property int index
                        name: modelData.guest ? lock.txt["auth.guest"] : modelData.name
                        subtitle: modelData.guest ? lock.txt["auth.guestHint"] : lock.txt["auth.role." + modelData.role]
                        colorIndex: modelData.guest ? 0 : modelData.color
                        guest: modelData.guest === true
                        focused: lock.cursorShown && lock.cursor === index
                        onChosen: { lock.cursorShown = false; lock.choose(modelData) }
                    }
                }
            }
        }

        RowLayout {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: Theme.margin }
            spacing: Theme.gap * 2
            Text { text: lock.txt["hint.hint_sign_in"]; color: Theme.textFaint; font.pixelSize: Theme.label }
            Rectangle { Layout.preferredWidth: Theme.hairline; Layout.preferredHeight: Theme.label; color: Theme.strokeStrong }
            Icon { path: Icons.steeringWheel; size: 16; strokeWidth: 1.5; color: Theme.textFaint }
            Text { text: lock.txt["auth.lock.wheelHint"]; color: Theme.textFaint; font.pixelSize: Theme.label }
        }
    }

    // ---------- one profile's sign-in ----------
    Item {
        id: signIn
        anchors.fill: parent
        opacity: lock.selected !== null ? 1 : 0
        visible: opacity > 0
        enabled: lock.selected !== null
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.InOutCubic } }

        AppButton {
            anchors { left: parent.left; top: parent.top; margins: Theme.margin }
            text: lock.txt["auth.lock.back"]
            iconPath: Icons.arrowLeft
            kind: "ghost"
            onClicked: lock.back()
        }

        ColumnLayout {
            anchors.centerIn: parent
            spacing: Theme.gap * 2

            Avatar {
                Layout.alignment: Qt.AlignHCenter
                size: 64
                name: lock.selected ? lock.selected.name : ""
                colorIndex: lock.selected ? lock.selected.color : 0
                selected: true
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: lock.selected ? lock.selected.name : ""
                color: Theme.text
                font.pixelSize: Theme.heading
            }
            Item { Layout.preferredHeight: Theme.gap }

            PinPad {
                id: pad
                Layout.alignment: Qt.AlignHCenter
                visible: !lock.faceMode
                keySize: lock.height < lock.compactHeight ? lock.keyCompact : lock.keyRegular
                busy: lock.locked
                wheelEnabled: lock.selected !== null
                onEdited: if (!lock.locked) { status = ""; statusColor = Theme.textDim }
                onSubmitted: (pin) => lock.submit(pin)
            }
            AppButton {
                Layout.alignment: Qt.AlignHCenter
                visible: lock.faceReady && !lock.faceMode
                text: lock.txt["auth.lock.useFace"]
                iconPath: Icons.scanFace
                kind: "ghost"
                compact: true
                onClicked: lock.useFace()
            }
            FaceScan {
                Layout.alignment: Qt.AlignHCenter
                visible: lock.faceMode
                mode: "recognize"
                diameter: 280
                cancelText: lock.txt["auth.lock.usePin"]
                onCancelled: lock.faceMode = false
                onRetryRequested: backend.startFaceSignIn()
            }
        }
    }

    // ---------- the welcome after sign-in ----------
    FocusScope {
        id: greeter
        anchors.fill: parent
        opacity: 0
        visible: lock.greeting
        enabled: lock.greeting

        Keys.onPressed: (event) => { lock.skipGreeting(); event.accepted = true }
        TapHandler { onTapped: lock.skipGreeting() }
        Rectangle { anchors.fill: parent; color: Theme.bg }
        ColumnLayout {
            anchors.centerIn: parent
            spacing: Theme.gap * 2
            Avatar {
                Layout.alignment: Qt.AlignHCenter
                size: 80
                name: lock.greetedName
                colorIndex: lock.greetedColor
            }
            Caption {
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: Theme.gap
                text: lock.txt["auth.greeting"]
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                Layout.maximumWidth: lock.width - 2 * lock.sideMargin
                horizontalAlignment: Text.AlignHCenter
                text: lock.greetedName
                color: Theme.text
                font.pixelSize: Theme.display
                font.weight: Theme.weightDisplay
                elide: Text.ElideRight
            }
            TwoLines { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: Theme.gap * 2 }
        }

        SequentialAnimation {
            id: arrive
            NumberAnimation { target: greeter; property: "opacity"; to: 1; duration: Theme.normal; easing.type: Easing.InOutCubic }
            PauseAnimation { duration: lock.greetingHoldMs }
            ScriptAction { script: leave.restart() }
        }
        SequentialAnimation {
            id: leave
            NumberAnimation { target: greeter; property: "opacity"; to: 0; duration: Theme.normal; easing.type: Easing.InOutCubic }
            // After a face sign-in the scan still holds the gate; both end together so the screen unloads.
            ScriptAction { script: { lock.greeting = false; lock.faceMode = false } }
        }
    }
}
