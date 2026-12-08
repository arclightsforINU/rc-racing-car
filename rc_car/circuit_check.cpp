#include "circuit_check.h"

#include "settings.h"
#include "sonar.h"
#include "wheel_speed.h"

namespace {

using RefusalPredicate = bool (*)(bool linkAlive, const DriveState& drive);

bool ignitionIsOn(bool, const DriveState& drive) { return drive.ignitionOn; }
bool notInPark(bool, const DriveState& drive) { return drive.gear != GEAR_P; }
bool linkIsDown(bool linkAlive, const DriveState&) { return !linkAlive; }

struct RefusalRule {
  RefusalPredicate refuses;
  TestRefusal why;
};
// The first rule that holds is the reason given.
const RefusalRule REFUSALS[] = {{ignitionIsOn, REFUSED_IGNITION}, {notInPark, REFUSED_GEAR}, {linkIsDown, REFUSED_LINK}};

TestRefusal refusalFor(bool linkAlive, const DriveState& drive) {
  for (const RefusalRule& rule : REFUSALS) {
    if (rule.refuses(linkAlive, drive)) return rule.why;
  }
  return REFUSED_NONE;
}

TestState current;
TestRefusal refused = REFUSED_NONE;
TestSense latest = {};
uint16_t senseReadings = 0;
uint32_t nextSenseMs = 0;
uint16_t pulsesAtStart = 0;

void takeSense() {
  latest.pot = analogRead(PIN_POT);
  latest.light = analogRead(PIN_LIGHT_SENSOR);
  latest.rearCm = sonar::distanceCm(SONAR_REAR);
  latest.frontCm = sonar::distanceCm(SONAR_FRONT);
  latest.pulses = wheel_speed::pulseCount() - pulsesAtStart;
  senseReadings++;
}

}  // namespace

namespace circuit_check {

TestState update(const TestState& command, bool linkAlive, const DriveState& drive, uint32_t now) {
  refused = command.active ? refusalFor(linkAlive, drive) : REFUSED_NONE;
  bool wasActive = current.active;
  current = command.active && refused == REFUSED_NONE ? command : TestState();
  if (current.active && !wasActive) {
    pulsesAtStart = wheel_speed::pulseCount();
    nextSenseMs = now;
  }
  if (current.active && static_cast<int32_t>(now - nextSenseMs) >= 0) {
    takeSense();
    nextSenseMs = now + TEST_SENSE_PERIOD_MS;
  }
  return current;
}

uint16_t status() { return current.active ? 0x8000 | current.part << 8 | current.level : 0; }
TestRefusal refusal() { return refused; }
uint16_t senseCount() { return senseReadings; }
const TestSense& sense() { return latest; }

}  // namespace circuit_check
