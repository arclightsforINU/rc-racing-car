#include "drive.h"

#include <Servo.h>

#include "settings.h"
#include "sonar.h"
#include "status_frame.h"
#include "wheel_speed.h"
#include "wheel_link.h"

static_assert(ESC_NEUTRAL_US - ESC_MIN_US == ESC_MAX_US - ESC_NEUTRAL_US,
              "ESC range must be symmetric around neutral");

namespace {

// ---------- Throttle commands ----------

// A gear's request for the ESC. A direct request (brake, reverse entry) is sent
// as is; otherwise it is a throttle that is ramped up and cut instantly.
struct Request {
  int8_t pct;
  bool direct;
};

using DriveFn = Request (*)(const Inputs& in, uint8_t cap, uint32_t now);

struct GearSpec {
  uint8_t sharePct;   // of the max output
  bool stopRequired;  // entering or leaving this gear needs a stop and the brake
  DriveFn request;
};

// Reverse entry steps, used only while the ESC still takes a negative pulse as brake.
enum ReverseEntry : uint8_t { ENTRY_IDLE, ENTRY_BRAKE, ENTRY_NEUTRAL };

// What the ESC itself believes, inferred from the pulses it was given. It does
// not know the gear. A forward-brake-reverse ESC takes a negative pulse as a
// brake only after it has run forward; once that brake has ended in neutral,
// the next negative pulse is reverse.
struct EscModel {
  bool ranForward = false;
  bool brakeSeen = false;
  bool forwardPulse = false;  // output is beyond ESC_FORWARD_SURE_PCT
  uint32_t forwardSinceMs = 0;
};

Servo esc;
Servo steering;
DriveState current;
uint32_t bootMs = 0;
uint32_t ignitionSinceMs = 0;
uint32_t lastMovingMs = 0;
float potSmoothed = 100;
uint8_t maxOutputPct = 100;
bool armed = false;      // throttle released at least once since the link or ignition came up
EscModel escModel;
ReverseEntry reverseEntry = ENTRY_IDLE;
uint32_t reverseEntryMs = 0;

// ---------- Gears ----------

Request parkRequest(const Inputs&, uint8_t, uint32_t) { return {0, true}; }

// A negative pulse is a brake only while the ESC thinks it ran forward; after
// that brake the next one would be reverse, so the pedal then sends neutral.
Request forwardRequest(const Inputs& in, uint8_t cap, uint32_t) {
  if (in.brake == 0) return {static_cast<int8_t>(in.accel * cap / 100), false};
  return {static_cast<int8_t>(escModel.ranForward ? -static_cast<int>(in.brake) : 0), true};
}

// While the ESC thinks it ran forward it needs brake, neutral, then reverse.
// Otherwise it takes the first negative pulse as reverse, so reverse starts at once.
Request reverseRequest(const Inputs& in, uint8_t cap, uint32_t now) {
  bool wantsReverse = cap > 0 && in.brake == 0 && in.accel > 0;
  if (!wantsReverse) {
    reverseEntry = ENTRY_IDLE;
    return {0, true};
  }
  if (reverseEntry == ENTRY_IDLE && escModel.ranForward) {
    reverseEntry = ENTRY_BRAKE;
    reverseEntryMs = now;
  }
  if (reverseEntry == ENTRY_BRAKE) {
    if (now - reverseEntryMs < REVERSE_ENTRY_BRAKE_MS) return {-static_cast<int8_t>(REVERSE_ENTRY_BRAKE_PCT), true};
    reverseEntry = ENTRY_NEUTRAL;
    reverseEntryMs = now;
  }
  if (reverseEntry == ENTRY_NEUTRAL) {
    if (now - reverseEntryMs < REVERSE_ENTRY_NEUTRAL_MS) return {0, true};
    reverseEntry = ENTRY_IDLE;
  }
  return {static_cast<int8_t>(-(in.accel * cap / 100)), false};
}

const GearSpec GEARS[GEAR_COUNT] = {
    /* R */ {GEAR_SHARE_R_PCT, true, reverseRequest},
    /* P */ {0, true, parkRequest},
    /* 1 */ {GEAR_SHARE_1_PCT, false, forwardRequest},
    /* 2 */ {GEAR_SHARE_2_PCT, false, forwardRequest},
    /* 3 */ {GEAR_SHARE_3_PCT, false, forwardRequest},
};

// ---------- Rules ----------

bool brakeHeld(const Inputs& in) { return in.brake > 0; }
bool stoppedLongEnough(uint32_t now) { return now - lastMovingMs >= SHIFT_STOP_MS; }

bool canStartIgnition(const Inputs& in) { return current.gear == GEAR_P && brakeHeld(in); }
bool canStopIgnition() { return current.gear == GEAR_P; }

bool shiftNeedsStop(Gear from, Gear to) { return GEARS[from].stopRequired || GEARS[to].stopRequired; }
bool canShift(Gear from, Gear to, const Inputs& in, uint32_t now) {
  if (!current.ignitionOn) return false;
  return !shiftNeedsStop(from, to) || (stoppedLongEnough(now) && brakeHeld(in));
}

// ---------- Caps: each only lowers the limit, the lowest wins ----------

struct Cap {
  uint8_t pct;
  Limit why;
};

using CapFn = Cap (*)(const Inputs& in, uint32_t now);

Cap blockedIf(bool blocked, Limit why) { return {static_cast<uint8_t>(blocked ? 0 : 100), why}; }

Cap capLinkLost(const Inputs& in, uint32_t) { return blockedIf(!in.linkAlive, LIMIT_LINK_LOST); }
Cap capArming(const Inputs&, uint32_t now) { return blockedIf(now - bootMs < BOOT_NEUTRAL_MS, LIMIT_ARMING); }
Cap capIgnitionOff(const Inputs&, uint32_t) { return blockedIf(!current.ignitionOn, LIMIT_IGNITION_OFF); }
Cap capRunTime(const Inputs&, uint32_t) { return blockedIf(current.timeStop, LIMIT_TIME_STOP); }
Cap capPark(const Inputs&, uint32_t) { return blockedIf(current.gear == GEAR_P, LIMIT_PARK); }
Cap capRearProximity(const Inputs&, uint32_t) {
  return blockedIf(current.gear == GEAR_R && sonar::distanceCm(SONAR_REAR) <= REAR_STOP_CM, LIMIT_REAR_STOP);
}
Cap capThrottleHeld(const Inputs&, uint32_t) { return blockedIf(!armed, LIMIT_THROTTLE_HELD); }
Cap capGearAndPot(const Inputs&, uint32_t) {
  return {static_cast<uint8_t>(GEARS[current.gear].sharePct * maxOutputPct / 100),
          maxOutputPct < 100 ? LIMIT_POT : LIMIT_GEAR};
}

// The reported limit is the first of the lowest caps, so this order is the priority on a tie.
const CapFn CAPS[] = {capLinkLost, capArming,        capIgnitionOff,  capRunTime,
                      capPark,     capRearProximity, capThrottleHeld, capGearAndPot};

Cap finalCap(const Inputs& in, uint32_t now) {
  Cap lowest = {100, LIMIT_GEAR};
  for (CapFn f : CAPS) {
    Cap c = f(in, now);
    if (c.pct < lowest.pct) lowest = c;
  }
  return lowest;
}

// ---------- Circuit check ----------

// Forward only, clamped, and only once the ESC has been armed with neutral and the link is up;
// ignition and gear do not matter, the circuit check has already required ignition off and P.
Request testRequest(const TestState& test, const Inputs& in, uint32_t now) {
  bool escCommanded = test.part == TEST_ESC;
  bool mayDrive = capArming(in, now).pct > 0 && capLinkLost(in, now).pct > 0;
  return {static_cast<int8_t>(escCommanded && mayDrive ? min(test.level, TEST_ESC_MAX_PCT) : 0), false};
}

// 0 = full left, 50 = centre, 100 = full right.
int8_t testSteer(const TestState& test) {
  return test.part == TEST_STEER ? static_cast<int8_t>(test.level * 2 - 100) : 0;
}

// ---------- Actions ----------

void applyGear(Gear to) {
  current.gear = to;
  reverseEntry = ENTRY_IDLE;
}

void shift(int8_t step, const Inputs& in, uint32_t now) {
  int8_t to = current.gear + step;
  if (to < 0 || to >= GEAR_COUNT) return;
  if (!canShift(current.gear, static_cast<Gear>(to), in, now)) return;
  applyGear(static_cast<Gear>(to));
}
void shiftDown(const Inputs& in, uint32_t now) { shift(-1, in, now); }
void shiftUp(const Inputs& in, uint32_t now) { shift(+1, in, now); }

void toggleIgnition(const Inputs& in, uint32_t now) {
  bool allowed = current.ignitionOn ? canStopIgnition() : canStartIgnition(in);
  if (!allowed) return;
  current.ignitionOn = !current.ignitionOn;
  ignitionSinceMs = now;
  armed = false;
}

struct ButtonAction {
  uint32_t mask;
  void (*run)(const Inputs& in, uint32_t now);
};
const ButtonAction ACTIONS[] = {
    {BTN_PADDLE_DOWN, shiftDown},
    {BTN_PADDLE_UP, shiftUp},
    {BTN_IGNITION, toggleIgnition},
};

// ---------- Measurements and outputs ----------

void readPot() {
  potSmoothed = potSmoothed * 0.9f + analogRead(PIN_POT) * 100.0f / 1023.0f * 0.1f;
  float travel = constrain(potSmoothed, POT_DEAD_LOW_PCT, POT_DEAD_HIGH_PCT) - POT_DEAD_LOW_PCT;
  float pct = travel * 100 / (POT_DEAD_HIGH_PCT - POT_DEAD_LOW_PCT);
  maxOutputPct = static_cast<uint8_t>(pct / MAX_OUTPUT_STEP_PCT + 0.5f) * MAX_OUTPUT_STEP_PCT;
}

void updateRunTime(uint32_t now) {
  uint32_t seconds = current.ignitionOn ? (now - ignitionSinceMs) / 1000 : 0;
  current.runSeconds = min(seconds, static_cast<uint32_t>(0xFFFF));
  current.timeWarn = current.runSeconds >= RUN_WARN_S;
  current.timeStop = current.runSeconds >= RUN_STOP_S;
}

// Rising output follows the ramp from zero; anything lower, or a change of
// direction, restarts from zero so the ESC never sees a jump up.
int8_t ramped(int8_t from, int8_t to) {
  int8_t base = (from * to > 0) ? from : 0;
  if (abs(to) <= abs(base)) return to;
  return base + constrain(to - base, -THROTTLE_RAMP_STEP, THROTTLE_RAMP_STEP);
}

void trackEsc(int8_t pct, uint32_t now) {
  EscModel& m = escModel;
  bool braking = pct < 0;
  bool forward = pct > static_cast<int8_t>(ESC_FORWARD_SURE_PCT);

  if (braking && m.ranForward) m.brakeSeen = true;
  if (!braking && m.brakeSeen) {
    m.ranForward = false;
    m.brakeSeen = false;
  }

  if (forward && !m.forwardPulse) m.forwardSinceMs = now;
  m.forwardPulse = forward;
  if (forward && now - m.forwardSinceMs >= ESC_CONFIRM_MS) {
    m.ranForward = true;
    m.brakeSeen = false;
  }
}

void writeEsc(int8_t pct) {
  esc.writeMicroseconds(ESC_NEUTRAL_US + static_cast<int32_t>(pct) * (ESC_MAX_US - ESC_NEUTRAL_US) / 100);
}

void writeSteering(int8_t demand) {
  int8_t s = STEER_REVERSE ? -demand : demand;
  steering.writeMicroseconds(STEER_CENTER_US + static_cast<int32_t>(s) * STEER_RANGE_US / 100);
}

}  // namespace

namespace drive {

void begin(uint32_t now) {
  esc.attach(PIN_ESC, ESC_MIN_US, ESC_MAX_US);
  steering.attach(PIN_STEER);
  writeEsc(0);
  writeSteering(0);
  bootMs = now;
  lastMovingMs = now;
  potSmoothed = analogRead(PIN_POT) * 100.0f / 1023.0f;
}

void update(const Inputs& in, uint32_t now) {
  readPot();
  for (const ButtonAction& a : ACTIONS) {
    if (in.pressed & a.mask) a.run(in, now);
  }
  armed = in.linkAlive && (armed || in.accel == 0);
  updateRunTime(now);

  Cap cap = finalCap(in, now);
  current.limit = cap.why;
  current.maxOutputPct = maxOutputPct;
  Request r = in.test.active ? testRequest(in.test, in, now) : GEARS[current.gear].request(in, cap.pct, now);
  current.output = r.direct ? r.pct : ramped(current.output, r.pct);
  trackEsc(current.output, now);
  // Brake output does not count as moving, or the stop that a shift to P waits for could never come.
  bool movingNow = (!r.direct && current.output != 0) || wheel_speed::cmPerSecond() != 0;
  if (movingNow) lastMovingMs = now;
  // Latched on its own, not read from lastMovingMs, which starts at boot.
  current.moving = movingNow || (current.moving && !stoppedLongEnough(now));

  writeEsc(current.output);
  writeSteering(in.test.active ? testSteer(in.test) : in.steer);
}

const DriveState& state() { return current; }

}  // namespace drive
