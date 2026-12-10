# UI design rules

One design language for every screen. A screen that looks different from the others is a bug.

## Look: "copper night"

Reference: Genesis's own cockpit UI (GV80/G80 "copper design", Red Dot 2021: copper elements on
a dark, calm screen) and the brand's "two lines" signature (genesis.com design philosophy). The
goal is a quiet luxury instrument, not a dashboard template. What makes a UI read as generated
-- equal boxes in a grid, glassy cards with glows, a neon accent, an icon in a tinted square
before every title, gradient avatars, pills everywhere, everything centred -- is not used here.

1. Calm and sparse, never a packed dashboard. Each screen answers one question and shows its
   answer large; at most about five other facts are visible at once, small and dim. Everything
   else is one tap away (an expandable row, a detail sheet, another page) rather than listed.
   Show what matters in the current situation and hide what does not (a stage 2 sensor the car
   does not have, a zero counter, an empty trip): context decides, not completeness. A fact
   must be readable in one glance under 2 s (the NHTSA visual-manual distraction guideline's
   single-glance limit). Group by space and hairlines, not by boxes. Generous black space is
   part of the design.
2. Surfaces. The window is matte, warm near-black (light theme: warm ivory paper). No gradients,
   vignettes, glows or blurred blobs anywhere. `Panel` is a flat section by default: a small
   spaced label, a hairline under it, then content on the window colour. Only floating things
   (dialogs, sheets, drawers, menus, the alert card, toasts) use `Panel { raised: true }`: a flat
   `Theme.surface` with a 1 px `Theme.stroke` border, radius `Theme.radius` (6) and a soft shadow.
3. One accent: copper (`Theme.accent`), for the selected/active/focused thing and the main
   value of a gauge. Never a large fill, never decoration. Text on copper is `Theme.accentInk`.
4. Two lines. The signature mark is two parallel 1 px copper lines `Theme.lineGap` (3 px) apart
   (`TwoLines` component). It marks the active nav item, the selected segment and the one key
   divider on a hero screen. Use nothing else as an active indicator; do not use it as filler.
5. Type: Pretendard. Large readouts `Theme.weightDisplay` (ExtraLight) with tabular figures
   (`font.features: { "tnum": 1 }`). Section labels: `Theme.label` size, `Theme.weightLabel`
   (Medium), `font.letterSpacing: Theme.labelSpacing`, `font.capitalization: Font.AllUppercase`
   (no effect on Hangul), colour `Theme.textFaint`. Body text Regular. Nothing heavier than
   Medium except the one title of a sheet or dialog (DemiBold). Sizes from Theme only:
   displayXL 120, display 72, title 28, heading 20, body 17, label 13, caption 12. Glanceable
   driving values use display sizes; nothing the driver must read while driving is smaller than
   `Theme.body`. Left-align text in panels; centre only hero readouts and empty/state placeholders
   (rule 15).
6. Icons: thin stroked Lucide/Tabler glyphs (stroke 1.5) in `Theme.textDim`, only where they
   carry meaning (navigation, buttons, telltales). No icon before a panel title, no icon inside
   a tinted tile.
7. Status colours keep ISO 2575 meaning and nothing else: `Theme.red` act now / stopped,
   `Theme.amber` act soon / limited, `Theme.green` a system is on / OK, `Theme.blue` high beam.
   `Theme.levelColor(level)` maps alert levels 0 info (text colour), 1 caution, 2 warning. Show
   status as coloured text or a 6 px dot before text, not as filled pills or glowing halos.
   Telltales (filled MDI glyphs via `Telltale`) are flat: lit in their colour, unlit very faint.
8. Controls: rectangles with `Theme.radiusSmall` (4). Primary button: copper fill, accentInk
   text. Secondary: 1 px `Theme.strokeStrong` outline. Ghost: text only. `Segmented`: plain text
   options, the selected one in `Theme.text` with `TwoLines` under it. Switch and slider: thin
   tracks, copper when on/filled. Touch targets stay >= `Theme.touch` (48 px) even when the
   visible shape is smaller; every interactive element shows hover and press (a faint
   `Theme.surfaceHigh` wash, no scaling bounce).
9. Avatars: a monogram in a thin ring of the user's muted colour (`Theme.avatarColors`), no
   gradient fill; the selected one gets a copper ring.
10. Missing values are `Fmt.none` ("--") in `Theme.textFaint`, never 0. Use `Fmt.*` for numbers.
11. Spacing on an 8 px grid (`Theme.gap`), page margins 32, section gaps 32-48, `Theme.pad` (24)
    inside raised panels.
12. Motion is calm: `Theme.fast` (140 ms) hover/press, `Theme.normal` (280 ms) state changes,
    `Theme.slow` (480 ms) entrances, `Easing.InOutCubic`. Gauges glide with `SmoothedAnimation`;
    no springs, no bounce, no scaling pops. No flashing except turn signals and hazard, which
    follow the car's own on/off bits (the car blinks them at 1.5 Hz).
13. No MultiEffect / Qt5Compat effects: they do not render offscreen.
14. Text is never hard-coded: `txt["key"]` where `readonly property var txt: backend.strings`.
    Add keys in `app/strings/<area>.py` (KO and EN dicts with the same keys; `strings.load()`
    refuses a missing or duplicate key). Korean is the default language; keep labels short.

15. Empty and state placeholders (nothing recorded yet, a device that does not answer, a picture
    that is not there) use `components/EmptyState`: an optional icon, a title (`Theme.heading`,
    Light), an optional body line (`Theme.textDim`), then the actions, as one block centred
    horizontally and vertically in the area it stands for, every line centre-aligned, text at most
    480 px wide. Never a left-aligned card in a corner. Wording says what is missing and what to do.

## Components (app/qml/components, import "../components")

Theme, Icons, Telltales, Fmt, Feedback (singletons; Feedback.tap/toggle/select/open/close/confirm/
error play the touch sounds -- AppButton, IconButton, AppSwitch, Segmented, ListRow and the shell
already call them, so a screen only calls Feedback for its own TapHandlers); Icon {path, color, size, filled, strokeWidth};
Panel {title, padding, raised, accentEdge, actions: [...]; children go into a ColumnLayout, use
Layout.fillWidth}; TwoLines {width}; AppButton {text, kind: primary|secondary|danger|ghost,
iconPath, compact}; IconButton {iconPath, badge, active, diameter}; Pill {text, tone, iconPath,
solid}; Segmented {options: [{value, label}], value, activated(value)}; AppSwitch {checked};
AppSlider (Slider); ListRow {iconPath, iconTint, title, subtitle, selected, trailing: [...],
tapped()}; Readout {label, value (string), unit, size, color, align}; Telltale {path, on, color,
size}; Avatar {name, colorIndex, size, selected, guest}; StripChart {series: [{values, color}],
minValue, maxValue, marks: [{value, color}], unit}; Backdrop.

Also shared: Disclosure {label, summary, summaryColor, expanded, flick, toggled(); the one child is the
opened content, built only while open; put a hairline above the first row}; EmptyState {iconPath,
title, body; children are the actions}; Caption (the small spaced label); Notice {tone, title, text};
StatusText {text, tone, size}; StatusDot {tone} and Tone (ok/idle/off/warn/fail look); DetailLine
{label, value, tone, mono}; BipolarBar {value, markAt, markTone}; LevelBar; Zones (singleton: the one
distance rule, red up to 30 cm, amber to 60, green beyond, range 100, also the rear beep stages; `Zones.color(cm, none)`); `Fmt.steering(pct, txt)`; Chevron; BlockerRow; ChoiceRow (a selectable list
row with the two lines); ScrollPage (a Flickable with a column; `gutter`, `maxContentWidth`,
`spacing`) with SlimScrollBar.

A new reusable piece goes into components/ as soon as a second screen folder needs it (never
import another screen's folder); otherwise keep it in the screen's own folder (e.g. qml/drive/).

## Shell services (from any screen)

`app.navigate(key)`, `app.toast("info"|"error", text)`, `app.confirm({title, body, confirmText,
danger, onConfirm})`, `app.disconnect()` (asks first when the car is in gear),
`app.switchUser(id)` (ends the session and opens the lock screen on that profile; the cockpit
refuses while the car is driving), `app.openNotifications()`. The shell already shows: status bar,
alert card (also over the lock screen), notification drawer, toasts, replay transport bar. Screens
do not repeat those. Every session opens on the Drive page.

## Data (backend.<map>, refreshed every 20 ms; see carlink/views.py and app/bridge.py)

A Python `None` in a map reaches QML as `undefined`, not `null`: where a value below is "null" or
"or null", test `=== undefined` (or truthiness), never `=== null`. tests/test_strings.py fails on a
`backend.* === null`.

- car: present, live, hint, gear ("R","P","1","2","3" or ""), ignition, output (-100..100 %),
  steering (-100..100), capPct (the gear's share of the max output, % or null), maxOutputPct (the
  potentiometer's max output % or null), gaugeRangePct ([reverse, forward] % the drive gauge spans),
  limit (carlink Limit name lower-case or ""),
  headlightMode ("off","on","auto","not_reported" or ""), wiper (0,1,2), face (LCD face rule
  1..6, 7 while the LCD shows a cue's message), lcdText (the two 16-character LCD rows while face
  is 7 and the cue is known, else []), hasFrontSonar, hasWheelSpeed (stage 2 parts the car says
  are fitted; a part that is not fitted is hidden, not shown as a fault), speedCmS, frontCm, rearCm, batteryMv (null = not measured), runTimeS, remainingS, warnAtS (480),
  stopAtS (600), seq, statusBits, and booleans headlight, highBeam, left, right, hazard, brake,
  reverse, signalLost, emergencyBrake, schoolZone, batteryWarning, batteryStop, timeWarning,
  timeStop, sensorFault.
- wheel: present, name, backend, problem, devices [names], choice, steering (raw or null),
  steeringPct (-100..100), brakePct, accelPct (0..100), brakeRaw, accelRaw (raw, FULL=released),
  buttons (bit n-1 = button n), dpad (hundredths of a degree, 0xFFFF centred).
  Button map on the car: 1 left paddle gear down, 2 right paddle gear up, 3 headlights,
  4 wiper, 5 hazard, 13 ignition (with brake), D-pad up high beam (hold), left/right turn
  signals; laptop: 6 horn, 7 switch Drive/Wheel screen.
- link: running, connected, noResponse, wheelLost, error, port, baud (the fixed SERIAL_BAUD), intervalMs, txHz, rxHz,
  txFrames, rxFrames, seqGaps, rejected, txBytes, rxBytes, quality (0-100), controls [5],
  txHex, rxHex, rxAgeMs, carAnswering, logPath, logError, console [{at: "HH:MM:SS", text}] (the
  car's own lines this connection, oldest first: version and fitted parts, reset cause, LCD,
  sonar faults, supply voltage), portKind ("arduino"|"bluetooth"|"other": how the car is reached),
  portFault / carFault (a carlink.faults key such as "port_gone.bluetooth" or "noise.arduino", or "";
  portFault is a fault of the port, carFault one of the car beyond it; the text is
  txt["health.reason." + key], the same words the self-check uses), carRestarts, sketchVersion.
  A text that depends on the port kind exists once per kind in the strings (`<key>.arduino`,
  `.bluetooth`, `.other`); tests/test_strings.py checks every one exists.
- circuit (carlink/circuit.py `CircuitCheck.view`, app/qml/diagnostics/circuit/): open, phase ("idle", "confirm", "wait",
  "run", "ask", "sense", "failed", "results"), active, blocker ("replay", "silent", "session", "ignition", "gear" or ""),
  step / stage (ids that build the strings keys circuit.step.*, circuit.q.*), stepNumber, stepCount, answers, ackLevel,
  partNumber, repeatable, arming, sense {value, max, marks, prompt, args, goals} (sensor steps), remainingS, passed,
  failure {step, outcome, reason, circuit, also} (outcome "pass", "fail", "refused", "skipped", "unanswered"; reason is the
  suffix of circuit.fix.*), results [same fields + detail], counts. `backend.circuitInfo(id)` is the design page's card
  (title, pin, job, path, check, drawings [{key, url}]) in the interface language, texts as Qt RichText.
- health [{key, state: "ok"|"warn"|"fail"|"off", reason, text}] (carlink/health.py, every 100 ms),
  one row per part in this order: wheel, port, link, car, supply, lcd, rear_sonar, front_sonar,
  wheel_speed, camera, face, sound, log. Show txt["health." + key], txt["health.state." + state]
  and txt["health.reason." + reason] followed by ": " + text when text is not empty. "off" is a
  part not in use (not connected, not fitted, switched off), never a fault.
- trip / lastTrip (null or): durationS, movingS, maxForwardPct, maxReversePct, shifts, warnings,
  minRearCm, gearS {gear: seconds}, distanceCm, maxSpeedCmS, avgSpeedCmS (null unless the car
  reported a wheel speed sensor during the trip).
- replay: active, name, positionS, durationS, playing, speed.
- alerts [{key, level, since, dismissed}] (txt["alert." + key + ".title"/".body"]; a key that depends on the
  port kind carries it: "no_response.bluetooth"; sonar faults are "sensor_fault.rear" / ".front"), history [{key, level, at, raised}] newest first.
- ports [{device, description, kind: arduino|bluetooth|other, notCar (the incoming Bluetooth port)}], runs [{path, name, sizeKb}],
  runDetail (after selectRun: path, error, name, started, durationS, frames, trip, t[], output[],
  steering[], rear[], gear[]), series {output, steering, accel, brake, rear: last 30 s at 10 Hz}.
- settings: language, theme, volume, drive_sound (electric|electric_soft|engine|off), drive_volume (the drive sound's level), touch_sounds, wheel, port, interval_ms, camera, camera_host,
  camera_greeting, fullscreen, problems, error. session: firstRun, user {id,name,role,color,hasFace} (absent, i.e. undefined in QML, for a guest or before sign-in; never compare with `=== null`),
  guest, mayDrive, active, admin, canChangeUser (false while the car is driving: present, live,
  ignition on, gear not P), changeUserBlocker ("gear" or ""), users [...], problems, error. night (bool).
  Leaving a session (sign out, another profile, guest) is refused by the cockpit while canChangeUser
  is false; screens disable those controls and show `txt["auth.shiftToP"]`. Configuration settings
  (cockpit.ADMIN_SETTINGS: port, interval, wheel, camera, camera host, camera greeting, the camera
  Wi-Fi join) and user management are admin-only in the cockpit (a PermissionError becomes a toast);
  every other setting is personal. Screens show admin-only rows read-only with `txt["auth.adminOnly"]`.
- face: available, reason (the engine's own text; diagnostics only), reasonKey (a strings key that says
  it in the interface language, "" when there is none; show this one on the sign-in screens), mode ("", "enroll", "recognize"), stage, prompt (a strings key such as
  "face.enroll.turn_left"), progress 0-1, poses {front, left, right, up, down: bool}, box
  {x, y, w, h} normalised 0-1 or null, frame (counts preview frames; the camera image is
  "image://face/preview/" + frame, already mirrored), userId (the matched user), done, failed.
- camera (carlink/camera_view.py): enabled, host (the settings camera, camera_host), state ("off",
  "connecting", "live", "lost" = was live, reopening every 2 s, "error" = never delivered a frame,
  "replay", "noVideo" = replay without a frame near the position), error (the reason, the camera's
  or the network's own text), frame (0 unless state is live or replay; otherwise a number that
  changes with every new picture: the image is "image://camera/live/" + frame, or ".../replay/" +
  frame; use `cache: false`), width, height, fps, ageMs (null until measured), recording,
  recordError, controlError, ssid, password (the camera's Wi-Fi), wifi {state: "idle"|"joining"|
  "joined"|"failed"|"unsupported", detail (the tool's text)}, settings {framesize, quality (JPEG
  quality, lower is better), brightness, hmirror, vflip (bool), ledIntensity (0-255)}; each null
  until the camera has answered /status. Framesize numbers are arduino-esp32 3.x: VGA 10, SVGA 11, HD 13.

Slots: connectCar(), disconnectCar(), refreshPorts(), setSetting(name, value), dismiss(key),
refreshRuns(), selectRun(path), openRun(path), closeRun(), play(bool), seek(s), setSpeed(x),
openLogFolder(), copyText(text), signInPin(id, pin) -> {ok, error, lockedForS, attemptsLeft},
signInGuest(), signOut(), addUser(name, role, color, pin) -> {ok, error, id}, removeUser(id),
startFaceEnroll(userId), startFaceSignIn(), stopFace(), setRole(id, role), setPin(id, pin),
renameUser(id, name), uiSound(name), setCameraControl(name, value) (a /control variable of the
camera: framesize, quality, brightness, hmirror, vflip, led_intensity; never blocks), takePhoto() ->
{ok, name, path, error}, joinCameraWifi() (runs off the UI thread; progress is camera.wifi),
circuitOpen(), circuitReview(), circuitStart(), circuitRerun(step), circuitAnswer(a), circuitConfirm(), circuitRepeat(),
circuitJudge(), circuitSkip(), circuitRetry(), circuitNext(), circuitLeave() (the circuit check wizard; leaving ends it),
exportReport() (writes ~/WheelMonitor/reports/report-<time>.zip with the app log, settings, the
newest run logs and a snapshot of these maps, never users.json; toasts the path and opens the folder).

Signals: toast(level, text), viewPressed() (wheel button 7: Drive <-> Wheel), infoPressed() (wheel
button 8: the Drive screen's next info view).

## Checking your work

    cd software/WheelMonitor
    uv run --python 3.12 --with-requirements requirements-dev.txt \
        python tools/screenshots.py OUT_DIR --scene driving reverse warning offline replay --page drive [--light]

Look at every PNG you produce (dark and light), at 1280x800 and 1920x1080 (`--size`). QML
warnings printed by the tool are failures.
