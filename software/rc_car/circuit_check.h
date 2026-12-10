// Circuit check: the laptop commands one part at a time through the test frame (wheel_link.h)
// and a person watches whether it works. While it runs every output other than the commanded
// part is at rest; accessories.cpp and drive.cpp obey the TestState this module returns.
#pragma once
#include "car_types.h"

enum TestRefusal : uint8_t { REFUSED_NONE, REFUSED_IGNITION, REFUSED_GEAR, REFUSED_LINK };

// Readings the "#sense:" console line shows, taken every TEST_SENSE_PERIOD_MS while the check runs.
struct TestSense {
  uint16_t pot;     // raw PIN_POT, 0..1023
  uint16_t light;   // raw PIN_LIGHT_SENSOR, 0..1023
  uint16_t rearCm;  // DISTANCE_NONE (status_frame.h) = no echo
  uint16_t frontCm;
  uint16_t pulses;  // wheel-speed pulses since the check began
};

namespace circuit_check {

// Call once per tick before the outputs are updated. `command` is the latest test frame as the
// link reports it. The check is accepted only with the ignition off, gear P and the control link
// alive; otherwise `refusal()` says why and every output stays under normal control.
TestState update(const TestState& command, bool linkAlive, const DriveState& drive, uint32_t now);

// For the console. 0 = off, else 0x8000 | part << 8 | level.
uint16_t status();
TestRefusal refusal();  // why the latest test frame is refused; REFUSED_NONE once frames stop or are accepted
uint16_t senseCount();  // increases with every new reading
const TestSense& sense();

}  // namespace circuit_check
