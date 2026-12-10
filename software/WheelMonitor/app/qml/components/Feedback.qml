pragma Singleton
import QtQuick

// Touch feedback sounds (carlink.sound.UI_SOUNDS). Components call these so every tap, toggle and
// page change sounds the same; the setting "touch_sounds" mutes them in one place.
QtObject {
    function play(name) {
        if (typeof backend !== "undefined") backend.uiSound(name)
    }
    function tap() { play("ui_tap") }
    function toggle() { play("ui_toggle") }
    function select() { play("ui_select") }
    function open() { play("ui_open") }
    function close() { play("ui_close") }
    function confirm() { play("ui_confirm") }
    function error() { play("ui_error") }
}
