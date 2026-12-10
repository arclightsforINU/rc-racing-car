import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"
import "shell"

ApplicationWindow {
    id: window
    width: 1280
    height: 800
    minimumWidth: 1100
    minimumHeight: 680
    visible: true
    title: txt["app.name"] + (backend.demo.on ? " " + txt["demo.title"] : "")
    color: Theme.bg

    readonly property var txt: backend.strings
    // The page being shown; tools/screenshots.py sets it directly.
    property int page: 0
    // Steps taken through the Drive screen's info views; the Drive screen takes it modulo its view count. Held here so
    // the view survives a visit to another page, and so the wheel's button 8 steps it on any page.
    property int driveInfoStep: 0
    readonly property var pages: [
        { key: "drive", icon: Icons.gauge, file: "screens/DriveScreen.qml" },
        { key: "car", icon: Icons.carFront, file: "screens/CarScreen.qml" },
        { key: "wheel", icon: Icons.steeringWheel, file: "screens/WheelScreen.qml" },
        { key: "connect", icon: Icons.plug, file: "screens/ConnectScreen.qml" },
        { key: "diagnostics", icon: Icons.activity, file: "screens/DiagnosticsScreen.qml" },
        { key: "camera", icon: Icons.video, file: "screens/CameraScreen.qml" },
        { key: "logs", icon: Icons.history, file: "screens/LogsScreen.qml" },
        { key: "settings", icon: Icons.settings, file: "screens/SettingsScreen.qml" }
    ]
    readonly property int drivePage: 0
    readonly property int wheelPage: 2
    // Every session starts on the Drive page, whoever used the app before.
    readonly property bool signedIn: backend.session.active === true
    onSignedInChanged: if (signedIn) page = drivePage

    // What screens may call: app.navigate("logs"), app.toast("error", text),
    // app.confirm({ title, body, confirmText, danger, onConfirm }), app.openNotifications().
    QtObject {
        id: app
        function navigate(key) {
            for (var i = 0; i < window.pages.length; ++i)
                if (window.pages[i].key === key) window.page = i
        }
        function toast(level, text) { toasts.show(level, text) }
        function confirm(options) { confirmDialog.ask(options) }
        function openNotifications() { notifications.open() }
        // Disconnecting while the car is in gear stops it; ask first.
        function disconnect() {
            var car = backend.car
            if (car.present && car.live && car.ignition && car.gear !== "P") {
                confirm({ title: txt["confirm.disconnectWhileDriving.title"], body: txt["confirm.disconnectWhileDriving.body"],
                          confirmText: txt["action.disconnect"], danger: true, onConfirm: backend.disconnectCar })
                return
            }
            backend.disconnectCar()
        }
        // Ends the session (the cockpit refuses while the car is driving) and opens the lock
        // screen on that profile; the lock screen reads `pending` while it loads.
        function switchUser(id) {
            lockScreen.pending = id
            backend.signOut()
            lockScreen.pending = ""
        }
    }

    Binding { target: Theme; property: "night"; value: backend.night }
    visibility: backend.settings.fullscreen ? Window.FullScreen : Window.Windowed

    Backdrop { anchors.fill: parent }

    Item {
        id: shell
        anchors.fill: parent
        visible: backend.session.active === true && !onboarding.active
        enabled: visible

        NavRail {
            id: rail
            anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
            pages: window.pages
            current: window.page
            onSelected: (index) => window.showPage(index)
        }
        StatusBar {
            id: statusBar
            anchors { left: rail.right; right: parent.right; top: parent.top }
            onNotificationsRequested: notifications.open()
        }
        Item {
            id: content
            anchors { left: rail.right; right: parent.right; top: statusBar.bottom; bottom: replayBar.top }
            Repeater {
                model: window.pages
                delegate: Loader {
                    id: pageLoader
                    required property var modelData
                    required property int index
                    anchors.fill: parent
                    active: index === window.page
                    visible: active
                    source: modelData.file
                    onLoaded: entrance.restart()
                    NumberAnimation {
                        id: entrance
                        target: pageLoader.item
                        property: "opacity"
                        from: 0; to: 1
                        duration: Theme.normal
                        easing.type: Easing.InOutCubic
                    }
                }
            }
            // The circuit check covers the Diagnostics page; leaving that page destroys it and ends the check.
            Loader {
                anchors.fill: parent
                active: backend.circuit.open === true && window.pages[window.page].key === "diagnostics"
                source: "diagnostics/circuit/CircuitCheck.qml"
            }
        }
        ReplayBar {
            id: replayBar
            anchors { left: rail.right; right: parent.right; bottom: parent.bottom }
        }
    }

    // The wizard creates the admin, which signs them in, before its face and done steps: it stays
    // loaded while it holds the gate instead of following firstRun.
    Loader {
        id: onboarding
        // hold mirrors item.holdGate: reading the item in `active` is a binding loop, since
        // `active` creates and destroys that item.
        property bool hold: false
        anchors.fill: parent
        active: backend.session.firstRun === true || hold
        source: "auth/Onboarding.qml"
        onLoaded: hold = item.holdGate
        Connections {
            target: onboarding.item
            function onHoldGateChanged() { onboarding.hold = onboarding.item.holdGate }
        }
    }
    Loader {
        id: lockScreen
        property bool hold: false   // as onboarding.hold: sign-in checks and the greeting keep the screen
        property string pending: ""   // the profile to open, set by app.switchUser
        anchors.fill: parent
        active: (!onboarding.active && backend.session.active !== true) || hold
        source: "auth/LockScreen.qml"
        onLoaded: {
            hold = item.holdGate
            if (pending !== "") item.openProfile(pending)
        }
        Connections {
            target: lockScreen.item
            function onHoldGateChanged() { lockScreen.hold = lockScreen.item.holdGate }
        }
    }

    // Alerts show over the lock screen too: the car's beeps have a visible reason before sign-in.
    // Under the status bar in the shell, at the top of the lock screen, which has none.
    AlertBanner {
        id: banner
        anchors {
            top: parent.top
            topMargin: (shell.visible ? Theme.statusBarHeight : 0) + Theme.gap * 2
            horizontalCenter: parent.horizontalCenter
        }
    }

    NotificationCenter { id: notifications }
    ToastHost { id: toasts }
    ConfirmDialog { id: confirmDialog }
    DemoKeysSheet { id: demoKeys }

    // Every way to change the page or the drive info (a click, Ctrl+1..8, the wheel's buttons) comes through
    // these, so each sounds the same.
    function showPage(index) {
        if (index === page) return
        Feedback.select()
        page = index
    }
    function stepDriveInfo() {
        Feedback.select()
        driveInfoStep++
    }

    // The wheel's program buttons, each carried out as the click it stands for.
    Connections {
        target: backend
        function onViewPressed() {
            if (shell.visible) window.showPage(window.page === window.drivePage ? window.wheelPage : window.drivePage)
        }
        function onInfoPressed() {
            if (shell.visible) window.stepDriveInfo()
        }
        function onPageStepPressed(step) {
            if (shell.visible) window.showPage((window.page + step + window.pages.length) % window.pages.length)
        }
        function onDismissPressed() {
            if (banner.dismissShown()) Feedback.tap()
        }
        function onMutePressed() {
            backend.toggleMute()
            Feedback.toggle()     // after the toggle: heard when the sound comes back
        }
        function onToast(level, text) { toasts.show(level, text) }
    }

    Repeater {
        model: window.pages
        delegate: Item {
            required property int index
            Shortcut {
                sequence: "Ctrl+" + (index + 1)
                enabled: shell.visible
                onActivated: window.showPage(index)
            }
        }
    }
    Shortcut {
        sequence: "F1"
        enabled: backend.demo.on
        onActivated: demoKeys.opened ? demoKeys.close() : demoKeys.open()
    }
    Shortcut {
        sequence: "F11"
        onActivated: backend.setSetting("fullscreen", !backend.settings.fullscreen)
    }
}
