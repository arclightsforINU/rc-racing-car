// The car: every 10 ms, read input -> circuit check -> sensors -> buttons, ignition, gears,
// lights, wiper -> output cap (lowest of all caps) -> ESC, steering, lamps -> LCD face -> status
// frame every 50 ms -> console line, if one is due. Nothing in the loop blocks (the supply
// measurement waits VCC_SETTLE_US once per VCC_PERIOD_MS).
//
// Only Arduino APIs are used here, so the same code runs on the UNO (rc_car.ino) and on a
// computer against stand-ins (software/rc_car_sim).

#include "car.h"

#include <Arduino.h>
#include <Wire.h>

#include "accessories.h"
#include "buzzer.h"
#include "circuit_check.h"
#include "console.h"
#include "drive.h"
#include "face.h"
#include "period.h"
#include "settings.h"
#include "sonar.h"
#include "status_frame.h"
#include "supply.h"
#include "wheel_link.h"
#include "wheel_speed.h"

namespace {
constexpr int8_t NO_SONAR = -1;

WheelLink link;
Period tick(TICK_MS);
Period statusPeriod(STATUS_PERIOD_MS);
Period sonarPeriod(SONAR_PERIOD_MS);

// The rear sensor is read only in R, the front one only in forward gears.
const int8_t SONAR_FOR_GEAR[GEAR_COUNT] = {SONAR_REAR, NO_SONAR, SONAR_FRONT, SONAR_FRONT, SONAR_FRONT};
const bool SONAR_INSTALLED[SONAR_COUNT] = {true, HAS_FRONT_SONAR};

// Pedal travel 0..65535 -> 0..100 with deadzone and saturation, on an exponential (log-taper) curve: the
// output doubles every PEDAL_DOUBLING_PCT of travel. Speed is felt by its ratio (Weber-Fechner), so equal
// pedal steps feel like equal steps; a linear map would make the first part of the travel feel abrupt.
// With 25 % doubling: a quarter of the travel gives 7 %, half 20 %, three quarters 47 %.
uint8_t pedalCurve(uint16_t raw) {
  float p = raw * 100.0f / 65535.0f;
  if (p <= PEDAL_DEADZONE_PCT) return 0;
  if (p >= PEDAL_TOP_PCT) return 100;
  float x = (p - PEDAL_DEADZONE_PCT) / (PEDAL_TOP_PCT - PEDAL_DEADZONE_PCT);
  float doublings = 100.0f / PEDAL_DOUBLING_PCT;
  float y = (pow(2.0f, doublings * x) - 1.0f) / (pow(2.0f, doublings) - 1.0f);
  return max(1, static_cast<int>(y * 100 + 0.5f));
}

// Wheel 0..65535 (32768 = centre) -> -100..100, centre deadband to straight.
int8_t steerPercent(uint16_t raw) {
  int32_t s = (static_cast<int32_t>(raw) - 32768) * 100 / 32767;
  s = constrain(s, -100, 100);
  return abs(s) < STEER_DEADBAND_PCT ? 0 : s;
}

Inputs readInputs() {
  const Controls& c = link.controls();
  Inputs in;
  in.linkAlive = link.alive();
  in.accel = pedalCurve(c.accel);
  in.brake = pedalCurve(c.brake);
  in.steer = steerPercent(c.steer);
  in.held = c.held;
  in.pressed = link.takePressed();
  in.cue = link.takeCue();
  return in;
}

// Normally the rear sensor is read only in R and the front one only in forward gears; the
// circuit check reads every fitted sensor whatever the gear.
void runSonar(Gear gear, bool testing, uint32_t now) {
  static SonarId lastFired = SONAR_FRONT;  // so the rear sensor goes first
  sonar::service(now);
  bool inUse[SONAR_COUNT];
  for (uint8_t id = 0; id < SONAR_COUNT; id++) {
    inUse[id] = SONAR_INSTALLED[id] && (testing || SONAR_FOR_GEAR[gear] == id);
    if (!inUse[id]) sonar::invalidate(static_cast<SonarId>(id));
  }
  SonarId next = sonar::nextInUse(inUse, lastFired);
  if (next == SONAR_COUNT || sonar::busy() || !sonarPeriod.due(now)) return;
  sonar::fire(next);
  lastFired = next;
}

// Frame layout: status_frame.h. The two sides share that table.
StatusReport buildReport(const Inputs& in, const DriveState& d, const AccessoryState& a) {
  StatusReport r;
  r.gear = d.gear;
  r.bits = statusBit(ST_IGNITION, d.ignitionOn) | statusBit(ST_BRAKE_LIGHT, a.brakeLight) |
           statusBit(ST_HEADLIGHT, a.headlights) | statusBit(ST_HIGH_BEAM, a.highBeam) |
           statusBit(ST_LEFT, a.left) | statusBit(ST_RIGHT, a.right) | statusBit(ST_HAZARD, a.hazard) |
           statusBit(ST_REVERSE_LIGHT, a.reverseLight) | statusBit(ST_LINK_LOST, !in.linkAlive) |
           statusBit(ST_EMERGENCY_BRAKE, d.emergencyBrake) |
           statusBit(ST_TIME_WARN, d.timeWarn) | statusBit(ST_TIME_STOP, d.timeStop) |
           statusBit(ST_SENSOR_FAULT, sonar::notAnswering());
  r.wiper = a.wiperMode;
  r.output = d.output;
  r.steering = in.steer;
  r.face = a.face;
  r.speedCmPerS = wheel_speed::cmPerSecond();
  r.frontCm = sonar::distanceCm(SONAR_FRONT);
  r.rearCm = sonar::distanceCm(SONAR_REAR);
  r.batteryMv = 0;
  r.limit = d.limit;
  r.lightMode = a.lightMode;
  r.runSeconds = d.runSeconds;
  r.maxOutputPct = d.maxOutputPct;
  r.hasFrontSonar = HAS_FRONT_SONAR;
  r.hasWheelSpeed = HAS_WHEEL_SPEED;
  return r;
}

}  // namespace

namespace car {

void begin(uint8_t resetFlags) {
  uint32_t now = millis();
  drive::begin(now);  // neutral to the ESC first; arming time counts from here
  link.begin();
  console::begin(resetFlags);
  accessories::begin(now);
  sonar::begin();
  if (HAS_WHEEL_SPEED) wheel_speed::begin();

  Wire.begin();
  Wire.setWireTimeout(WIRE_TIMEOUT_US, true);
  face::begin();
}

void service() {
  uint32_t now = millis();
  link.poll(now);
  if (!tick.due(now)) return;

  Inputs in = readInputs();
  in.test = circuit_check::update(link.testCommand(), in.linkAlive, drive::state(), now);
  if (HAS_WHEEL_SPEED) wheel_speed::service(now);
  drive::update(in, now);
  runSonar(drive::state().gear, in.test.active, now);
  accessories::update(in, drive::state(), now);
  buzzer::service(now);
  face::refresh();
  supply::service(now);
  if (statusPeriod.due(now)) sendStatusFrame(buildReport(in, drive::state(), accessories::state()));
  console::service(in.linkAlive);
}

}  // namespace car
