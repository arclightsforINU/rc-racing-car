// Ignition, gears, output caps, throttle shaping, ESC and steering servo.
#pragma once
#include "car_types.h"

namespace drive {

// Attaches the ESC and steering servo and starts the neutral arming period.
void begin(uint32_t now);
void update(const Inputs& in, uint32_t now);
const DriveState& state();

}  // namespace drive
