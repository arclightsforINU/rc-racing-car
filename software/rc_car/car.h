// The whole car behind two calls; rc_car.ino adds what only the board has (the watchdog).

#pragma once

#include <stdint.h>

namespace car {

// resetFlags: MCUSR as saved at start-up, for the console's reset line.
void begin(uint8_t resetFlags);
// Call as often as possible: polls the link and runs one control step when it is due.
void service();

}  // namespace car
