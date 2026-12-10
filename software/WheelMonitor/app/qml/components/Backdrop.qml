import QtQuick

// Window background: one matte, flat colour (DESIGN.md rule 2).
Rectangle {
    // Unused since the background became flat; kept only because auth/LockScreen.qml and
    // auth/Onboarding.qml still set it. Delete it together with those two bindings.
    property color glow: Theme.accent
    color: Theme.bg
}
