#include "accessories.h"

#include <Servo.h>

#include "buzzer.h"
#include "melody.h"
#include "settings.h"
#include "wheel_link.h"

namespace {

AccessoryState current;
Servo wiper;

// ---------- Headlights ----------

enum LightMode : uint8_t { LIGHT_OFF, LIGHT_ON, LIGHT_AUTO, LIGHT_MODE_COUNT };

LightMode lightMode = LIGHT_OFF;
uint16_t lightAccum = 0;  // CdS reading smoothed over 32 ticks, scaled by 32
bool dark = false;

bool lightNever() { return false; }
bool lightAlways() { return true; }
bool lightWhenDark() { return dark; }
bool (*const LIGHT_LIT[LIGHT_MODE_COUNT])() = {lightNever, lightAlways, lightWhenDark};

void readLightSensor() {
  lightAccum = lightAccum - lightAccum / 32 + analogRead(PIN_LIGHT_SENSOR);
  uint16_t level = lightAccum / 32;
  if (level < AUTO_LIGHT_ON_BELOW) dark = true;
  if (level > AUTO_LIGHT_OFF_ABOVE) dark = false;
}

// ---------- Headlamp escort ----------

bool escortRunning = false;
uint32_t escortStartMs = 0;

void updateEscort(uint32_t now) {
  escortRunning = escortRunning && now - escortStartMs < static_cast<uint32_t>(ESCORT_MS) + ESCORT_FADE_MS;
}

// Low-beam level for ESCORT_MS, then down to zero over ESCORT_FADE_MS.
uint8_t escortPct(uint32_t now) {
  if (!escortRunning) return 0;
  uint32_t elapsed = now - escortStartMs;
  if (elapsed < ESCORT_MS) return HEAD_LOW_PCT;
  return (ESCORT_MS + ESCORT_FADE_MS - elapsed) * HEAD_LOW_PCT / ESCORT_FADE_MS;
}

// ---------- Turn signals and hazard ----------

enum Side : uint8_t { SIDE_NONE, SIDE_LEFT, SIDE_RIGHT };

Side steerSide = SIDE_NONE;
Side laneSide = SIDE_NONE;
uint32_t laneStartMs = 0;
bool hazardSwitch = false;
bool essArmed = false;   // a hard brake began while the car was moving, and is still held
bool essHazard = false;  // hazard lamps on by the emergency stop signal

void updateSteerSignal(int8_t steer) {
  if (steer <= -static_cast<int8_t>(TURN_ON_PCT)) steerSide = SIDE_LEFT;
  else if (steer >= TURN_ON_PCT) steerSide = SIDE_RIGHT;
  else if (abs(steer) < TURN_OFF_PCT) steerSide = SIDE_NONE;
}

bool hardBrake(const Inputs& in) { return in.brake > BRAKE_FLASH_ABOVE_PCT; }

bool hazardWanted(const Inputs& in, const DriveState& drive) {
  return hazardSwitch || essHazard || !in.linkAlive || drive.timeStop;
}

// The car has stopped once a hard brake that began while it was moving is still held and
// DriveState::moving has ended. Hazards that are already on (any reason) stay as they are.
void updateEmergencyStop(const Inputs& in, const DriveState& drive) {
  essArmed = hardBrake(in) && (essArmed || drive.moving);
  if (essArmed && !drive.moving) {
    essHazard = essHazard || !hazardWanted(in, drive);
    essArmed = false;
  }
  essHazard = essHazard && in.accel < ESS_RELEASE_ACCEL_PCT;
}

bool blinkPhaseOn(uint32_t elapsed) { return elapsed % TURN_PERIOD_MS < TURN_PERIOD_MS / 2; }

bool laneRunning(uint32_t now) {
  return laneSide != SIDE_NONE && now - laneStartMs < static_cast<uint32_t>(LANE_BLINKS) * TURN_PERIOD_MS;
}

bool laneLit(Side side, uint32_t now) { return laneSide == side && laneRunning(now) && blinkPhaseOn(now - laneStartMs); }

bool turnLamp(Side side, bool hazard, uint32_t now) {
  bool continuous = (hazard || steerSide == side) && blinkPhaseOn(now);
  return continuous || laneLit(side, now);
}

// ---------- Lamp sequences ----------

// Any of these means the lamps are in use for a reason; the welcome sequence
// does not start then and ends at once. A lost link is covered by hazardWanted().
using LampPredicate = bool (*)(const Inputs& in, const DriveState& drive, uint32_t now);

bool parked(const Inputs&, const DriveState& drive, uint32_t) { return drive.gear == GEAR_P; }
bool ignitionIsOn(const Inputs&, const DriveState& drive, uint32_t) { return drive.ignitionOn; }
bool busyIgnition(const Inputs& in, const DriveState& drive, uint32_t now) { return ignitionIsOn(in, drive, now); }
bool busyGear(const Inputs& in, const DriveState& drive, uint32_t now) { return !parked(in, drive, now); }
bool busyBrake(const Inputs& in, const DriveState&, uint32_t) { return in.brake > 0; }
bool busyHazard(const Inputs& in, const DriveState& drive, uint32_t) { return hazardWanted(in, drive); }
bool busyTurn(const Inputs&, const DriveState&, uint32_t now) { return steerSide != SIDE_NONE || laneRunning(now); }
const LampPredicate LAMPS_BUSY[] = {busyIgnition, busyGear, busyBrake, busyHazard, busyTurn};

bool lampsFree(const Inputs& in, const DriveState& drive, uint32_t now) {
  for (LampPredicate busy : LAMPS_BUSY) {
    if (busy(in, drive, now)) return false;
  }
  return true;
}

// Both turn lamps blink together from the start, and the headlights rise to a peak and
// fall back, on the pins only: not part of the reported lamp state. One sequence runs at
// a time and a new one replaces it. It ends at once when `allowed` stops holding.
struct LampSequence {
  uint8_t blinks;
  uint16_t blinkPeriodMs;
  uint8_t headPeakPct;  // 0 = headlights unchanged
  uint16_t headUpMs;
  uint16_t headDownMs;
  LampPredicate allowed;
};
const LampSequence SEQUENCE_WELCOME = {WELCOME_BLINKS,     WELCOME_BLINK_PERIOD_MS,     WELCOME_HEAD_PEAK_PCT,
                                       WELCOME_LIGHTS_MS / 2, WELCOME_LIGHTS_MS / 2,    lampsFree};
const LampSequence SEQUENCE_LAMP_CHECK = {LAMP_CHECK_BLINKS, LAMP_CHECK_BLINK_PERIOD_MS, LAMP_CHECK_HEAD_PEAK_PCT,
                                          LAMP_CHECK_FADE_UP_MS, LAMP_CHECK_SETTLE_MS,   ignitionIsOn};
const LampSequence SEQUENCE_LOCK = {GOODBYE_BLINKS, GOODBYE_BLINK_PERIOD_MS, 0, 0, 0, parked};

// Indexed by Cue.
const LampSequence* const SEQUENCE_FOR_CUE[CUE_COUNT] = {nullptr, &SEQUENCE_WELCOME, nullptr,
                                                         nullptr, &SEQUENCE_LOCK,    &SEQUENCE_WELCOME};

const LampSequence* sequence = nullptr;
uint32_t sequenceStartMs = 0;

void startSequence(const LampSequence& s, uint32_t now) {
  sequence = &s;
  sequenceStartMs = now;
}

uint32_t sequenceLengthMs(const LampSequence& s) {
  return max(static_cast<uint32_t>(s.blinks) * s.blinkPeriodMs, static_cast<uint32_t>(s.headUpMs) + s.headDownMs);
}

void updateSequence(const Inputs& in, const DriveState& drive, uint32_t now) {
  const LampSequence* forCue = SEQUENCE_FOR_CUE[in.cue.cue];
  if (forCue != nullptr) startSequence(*forCue, now);
  bool over = sequence != nullptr && now - sequenceStartMs >= sequenceLengthMs(*sequence);
  if (over || (sequence != nullptr && !sequence->allowed(in, drive, now))) sequence = nullptr;
}

bool sequenceBlinkOn(uint32_t now) {
  if (sequence == nullptr) return false;
  uint32_t elapsed = now - sequenceStartMs;
  return elapsed < static_cast<uint32_t>(sequence->blinks) * sequence->blinkPeriodMs &&
         elapsed % sequence->blinkPeriodMs < sequence->blinkPeriodMs / 2;
}

uint8_t sequenceHeadPct(uint32_t now) {
  if (sequence == nullptr) return 0;
  uint32_t elapsed = now - sequenceStartMs;
  uint32_t up = sequence->headUpMs;
  uint32_t down = sequence->headDownMs;
  if (elapsed < up) return elapsed * sequence->headPeakPct / up;
  if (elapsed < up + down) return (up + down - elapsed) * sequence->headPeakPct / down;
  return 0;
}

// ---------- Wiper ----------

enum WiperMode : uint8_t { WIPER_OFF, WIPER_INTERMITTENT, WIPER_CONTINUOUS, WIPER_MODE_COUNT };

WiperMode wiperMode = WIPER_OFF;
bool sweeping = false;
uint32_t sweepStartMs = 0;
// Start-to-start time of sweeps per mode; 0 = never start one.
const uint16_t WIPER_START_INTERVAL_MS[WIPER_MODE_COUNT] = {0, WIPER_INTERVAL_MS, WIPER_SWEEP_MS};

// A started sweep always finishes, so the blade parks even if the mode changes midway.
void updateWiper(uint32_t now) {
  uint16_t interval = WIPER_START_INTERVAL_MS[wiperMode];
  if (!sweeping && interval > 0 && now - sweepStartMs >= interval) {
    sweeping = true;
    sweepStartMs = now;
  }
  uint32_t elapsed = now - sweepStartMs;
  sweeping = sweeping && elapsed < WIPER_SWEEP_MS;
  uint32_t half = WIPER_SWEEP_MS / 2;
  uint8_t degrees = sweeping ? min(elapsed, WIPER_SWEEP_MS - elapsed) * WIPER_SWEEP_DEG / half : 0;
  wiper.write(degrees);
}

// ---------- Buzzer ----------

enum BeepMode : uint8_t { BEEP_NONE, BEEP_REVERSE, BEEP_HORN, BEEP_LINK_LOST, BEEP_TEST };

struct BeepPattern {
  uint16_t periodMs;  // 0 = no repeating beep
  uint16_t onMs;
  uint16_t hz;        // 0 = silent
  bool steady;        // one tone without a duration, for as long as the mode lasts
};
const BeepPattern BEEPS[] = {
    /* none      */ {0, 0, 0, false},
    /* reverse   */ {BEEP_REVERSE_PERIOD_MS, BEEP_REVERSE_ON_MS, BEEP_REVERSE_HZ, false},
    /* horn      */ {0, 0, HORN_HZ, true},
    /* link lost */ {BEEP_LOST_PERIOD_MS, BEEP_LOST_ON_MS, BEEP_LOST_HZ, false},
    /* test      */ {0, 0, TEST_BUZZER_HZ, true},
};
uint32_t lastBeepMs = 0;
BeepMode lastBeepMode = BEEP_NONE;

bool beepLinkLost(const Inputs& in, const DriveState&) { return !in.linkAlive; }
bool beepHorn(const Inputs& in, const DriveState&) { return (in.held & BTN_HORN) != 0; }
bool beepReverse(const Inputs&, const DriveState& drive) { return drive.gear == GEAR_R; }

struct BeepRule {
  bool (*applies)(const Inputs& in, const DriveState& drive);
  BeepMode mode;
};
// Priority order: the first rule that applies owns the buzzer.
const BeepRule BEEP_RULES[] = {
    {beepLinkLost, BEEP_LINK_LOST}, {beepHorn, BEEP_HORN}, {beepReverse, BEEP_REVERSE}};

BeepMode beepMode(const Inputs& in, const DriveState& drive) {
  for (const BeepRule& rule : BEEP_RULES) {
    if (rule.applies(in, drive)) return rule.mode;
  }
  return BEEP_NONE;
}

// A beep with a duration ends by itself (buzzer.h). The car's own beeps and the horn
// take the buzzer from the melodies. A steady tone has no duration, so it is stopped
// before the melody runs and started after it: a melody that starts on the tick the
// horn ends must not be cut, and one the horn replaces must be.
void updateBuzzer(BeepMode mode, melody::Tune tune, uint32_t now) {
  const BeepPattern& p = BEEPS[mode];
  bool changed = mode != lastBeepMode;
  if (changed && BEEPS[lastBeepMode].steady) buzzer::stop();
  melody::update(tune, p.hz == 0, now);
  if (changed && p.steady) buzzer::play(p.hz, 0, now);
  lastBeepMode = mode;
  if (p.periodMs == 0 || now - lastBeepMs < p.periodMs) return;
  lastBeepMs = now;
  buzzer::play(p.hz, p.onMs, now);
}

// ---------- Message on the LCD ----------

enum MessageKind : uint8_t { MESSAGE_NONE, MESSAGE_SIGN_IN, MESSAGE_READY };

MessageKind messageKind = MESSAGE_NONE;
uint32_t messageStartMs = 0;
uint16_t messageMs = 0;

void showMessage(MessageKind kind, const LcdMessage& m, const char* name, uint16_t ms, uint32_t now) {
  face::setMessage(m.line1, m.line2 != nullptr ? m.line2 : name);
  messageKind = kind;
  messageStartMs = now;
  messageMs = ms;
}

void updateMessage(const CueEvent& cue, uint32_t now) {
  if (cue.cue != CUE_NONE) showMessage(MESSAGE_SIGN_IN, CUE_MESSAGES[cue.cue], cue.name, GREETING_MS, now);
  if (now - messageStartMs >= messageMs) messageKind = MESSAGE_NONE;
}

// ---------- Face: first matching rule wins, in the design's priority order ----------

using FacePredicate = bool (*)(const Inputs& in, const DriveState& drive, uint32_t now);

bool faceLinkLost(const Inputs& in, const DriveState&, uint32_t) { return !in.linkAlive; }
bool faceSignInMessage(const Inputs&, const DriveState&, uint32_t) { return messageKind == MESSAGE_SIGN_IN; }
bool faceReadyMessage(const Inputs&, const DriveState&, uint32_t) { return messageKind == MESSAGE_READY; }
bool faceBraking(const Inputs& in, const DriveState&, uint32_t) { return in.brake > 0; }
bool faceLookingBack(const Inputs&, const DriveState& drive, uint32_t) { return drive.gear == GEAR_R; }
bool faceFast(const Inputs& in, const DriveState& drive, uint32_t) { return drive.gear == GEAR_3 && in.accel > 0; }
bool faceSteerLeft(const Inputs& in, const DriveState&, uint32_t) { return in.steer <= -static_cast<int8_t>(FACE_STEER_PCT); }
bool faceSteerRight(const Inputs& in, const DriveState&, uint32_t) { return in.steer >= FACE_STEER_PCT; }
bool faceBlinking(const Inputs&, const DriveState&, uint32_t now) { return now % FACE_BLINK_PERIOD_MS < FACE_BLINK_MS; }
bool faceAlways(const Inputs&, const DriveState&, uint32_t) { return true; }

struct FaceRule {
  FacePredicate applies;
  FaceKind kind;
  uint8_t number;  // priority number reported in the status frame
};
// READY is not a sign-in message, so it reports the idle face's number: the laptop's mirror of
// the LCD builds its text from the last cue for number 7.
const FaceRule FACE_RULES[] = {
    {faceLinkLost, FACE_LOST, 1},    {faceSignInMessage, FACE_GREETING, 7}, {faceReadyMessage, FACE_GREETING, 6},
    {faceBraking, FACE_BRAKE, 2},    {faceLookingBack, FACE_BACK, 3},       {faceFast, FACE_FAST, 4},
    {faceSteerLeft, FACE_LEFT, 5},   {faceSteerRight, FACE_RIGHT, 5},       {faceBlinking, FACE_BLINK, 6},
    {faceAlways, FACE_IDLE, 6},
};

void updateFace(const Inputs& in, const DriveState& drive, uint32_t now) {
  for (const FaceRule& rule : FACE_RULES) {
    if (!rule.applies(in, drive, now)) continue;
    face::show(rule.kind);
    current.face = rule.number;
    return;
  }
}

// ---------- Lamp outputs ----------

uint8_t percentToPwm(uint8_t pct) { return pct * 255 / 100; }

uint8_t headlightPct(bool lowBeamWanted, uint8_t escort) {
  if (current.highBeam) return HEAD_HIGH_PCT;
  return max(lowBeamWanted ? HEAD_LOW_PCT : 0, escort);
}

uint8_t tailPct(const Inputs& in, const DriveState& drive, uint32_t now) {
  if (!drive.ignitionOn) return 0;
  if (in.brake == 0) return TAIL_PCT;
  if (!hardBrake(in)) return BRAKE_LIGHT_PCT;
  return (now / BRAKE_FLASH_HALF_MS) % 2 ? TAIL_PCT : BRAKE_LIGHT_PCT;
}

// ---------- Buttons ----------

void cycleHeadlights(uint32_t) {
  lightMode = static_cast<LightMode>((lightMode + 1) % LIGHT_MODE_COUNT);
  escortRunning = false;
}
void cycleWiper(uint32_t) { wiperMode = static_cast<WiperMode>((wiperMode + 1) % WIPER_MODE_COUNT); }
// The button turns off whatever hazard is showing, the emergency stop signal included.
void toggleHazard(uint32_t) {
  hazardSwitch = !(hazardSwitch || essHazard);
  essHazard = false;
}
void laneLeft(uint32_t now) { laneSide = SIDE_LEFT; laneStartMs = now; }
void laneRight(uint32_t now) { laneSide = SIDE_RIGHT; laneStartMs = now; }

struct ButtonAction {
  uint32_t mask;
  void (*run)(uint32_t now);
};
const ButtonAction ACTIONS[] = {
    {BTN_HEADLIGHT, cycleHeadlights}, {BTN_WIPER, cycleWiper}, {BTN_HAZARD, toggleHazard},
    {DPAD_LEFT, laneLeft},            {DPAD_RIGHT, laneRight},
};

// ---------- Circuit check ----------

uint8_t testLevel(const TestState& test, TestPart part) { return test.part == part ? test.level : 0; }

struct TestLamp {
  TestPart part;
  uint8_t pin;
  bool dimmable;  // PWM pin; the others are on for any level above 0
};
const TestLamp TEST_LAMPS[] = {
    {TEST_HEADLIGHT, PIN_HEADLIGHT, true},      {TEST_TAIL, PIN_TAIL, true},
    {TEST_TURN_LEFT, PIN_TURN_LEFT, false},     {TEST_TURN_RIGHT, PIN_TURN_RIGHT, false},
    {TEST_REVERSE_LIGHT, PIN_REVERSE_LIGHT, false},
};

// Every output is at rest except the commanded part, so one thing at a time can be seen to work.
// The reported lamp state is what the pins show. The LCD keeps its normal content unless it is
// the part under test.
void updateTest(const Inputs& in, const DriveState& drive, uint32_t now) {
  const TestState& test = in.test;
  for (const TestLamp& lamp : TEST_LAMPS) {
    uint8_t level = testLevel(test, lamp.part);
    if (lamp.dimmable) analogWrite(lamp.pin, percentToPwm(level));
    else digitalWrite(lamp.pin, level > 0);
  }
  current.hazard = false;
  current.highBeam = false;
  current.brakeLight = false;
  current.headlights = testLevel(test, TEST_HEADLIGHT) > 0;
  current.left = testLevel(test, TEST_TURN_LEFT) > 0;
  current.right = testLevel(test, TEST_TURN_RIGHT) > 0;
  current.reverseLight = testLevel(test, TEST_REVERSE_LIGHT) > 0;
  current.lightMode = lightMode;
  current.wiperMode = wiperMode;

  wiper.write(testLevel(test, TEST_WIPER) * WIPER_SWEEP_DEG / 100);

  melody::update(melody::TUNE_NONE, false, now);
  updateBuzzer(testLevel(test, TEST_BUZZER) > 0 ? BEEP_TEST : BEEP_NONE, melody::TUNE_NONE, now);

  if (testLevel(test, TEST_LCD) > 0) {
    face::show(FACE_TEST);
    current.face = 6;
    return;
  }
  updateFace(in, drive, now);
}

// ---------- Ignition ----------

void ignitionStarted(uint32_t now) {
  escortRunning = false;
  startSequence(SEQUENCE_LAMP_CHECK, now);
  showMessage(MESSAGE_READY, READY_MESSAGE, "", READY_MS, now);
}

// The lamps' state is still the last tick's here.
void ignitionStopped(uint32_t now) {
  escortRunning = current.headlights;
  escortStartMs = now;
}

struct IgnitionEdge {
  melody::Tune tune;
  void (*run)(uint32_t now);
};
// Indexed by the new ignition state.
const IgnitionEdge IGNITION_EDGES[] = {{melody::TUNE_IGNITION_OFF, ignitionStopped},
                                       {melody::TUNE_IGNITION_ON, ignitionStarted}};
bool ignitionWas = false;

// The tune of an ignition change replaces the cue's.
melody::Tune followIgnition(bool on, melody::Tune cueTune, uint32_t now) {
  if (on == ignitionWas) return cueTune;
  ignitionWas = on;
  IGNITION_EDGES[on].run(now);
  return IGNITION_EDGES[on].tune;
}

// Indexed by Cue.
const melody::Tune TUNE_FOR_CUE[CUE_COUNT] = {melody::TUNE_NONE,    melody::TUNE_WELCOME, melody::TUNE_DENIED,
                                              melody::TUNE_LOCKED,  melody::TUNE_GOODBYE, melody::TUNE_GREET};

}  // namespace

namespace accessories {

void begin(uint32_t now) {
  pinMode(PIN_TURN_LEFT, OUTPUT);
  pinMode(PIN_TURN_RIGHT, OUTPUT);
  pinMode(PIN_REVERSE_LIGHT, OUTPUT);
  pinMode(PIN_HEADLIGHT, OUTPUT);
  pinMode(PIN_TAIL, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  wiper.attach(PIN_WIPER);
  wiper.write(0);
  sweepStartMs = now;
  lightAccum = analogRead(PIN_LIGHT_SENSOR) * 32;
}

void update(const Inputs& in, const DriveState& drive, uint32_t now) {
  if (in.test.active) return updateTest(in, drive, now);
  for (const ButtonAction& a : ACTIONS) {
    if (in.pressed & a.mask) a.run(now);
  }
  readLightSensor();
  updateSteerSignal(in.steer);
  melody::Tune tune = followIgnition(drive.ignitionOn, TUNE_FOR_CUE[in.cue.cue], now);
  updateSequence(in, drive, now);
  updateMessage(in.cue, now);
  updateEscort(now);
  updateEmergencyStop(in, drive);

  current.hazard = hazardWanted(in, drive);
  current.left = turnLamp(SIDE_LEFT, current.hazard, now);
  current.right = turnLamp(SIDE_RIGHT, current.hazard, now);
  current.highBeam = drive.ignitionOn && (in.held & DPAD_UP) != 0;
  uint8_t headlight = headlightPct(drive.ignitionOn && LIGHT_LIT[lightMode](), escortPct(now));
  current.headlights = headlight > 0;
  current.reverseLight = drive.gear == GEAR_R;
  current.brakeLight = drive.ignitionOn && (in.brake > 0 || drive.emergencyBrake);
  current.lightMode = lightMode;
  current.wiperMode = wiperMode;

  digitalWrite(PIN_TURN_LEFT, current.left || sequenceBlinkOn(now));
  digitalWrite(PIN_TURN_RIGHT, current.right || sequenceBlinkOn(now));
  digitalWrite(PIN_REVERSE_LIGHT, current.reverseLight);
  analogWrite(PIN_HEADLIGHT, percentToPwm(max(headlight, sequenceHeadPct(now))));
  analogWrite(PIN_TAIL, percentToPwm(tailPct(in, drive, now)));

  updateWiper(now);
  updateBuzzer(beepMode(in, drive), tune, now);
  updateFace(in, drive, now);
}

const AccessoryState& state() { return current; }

}  // namespace accessories
