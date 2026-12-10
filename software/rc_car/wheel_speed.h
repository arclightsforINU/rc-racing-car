// Wheel speed from TCRT5000 pulses on D2 (INT0). Display only.
#pragma once
#include <Arduino.h>

namespace wheel_speed {

void begin();
void service(uint32_t now);
uint16_t cmPerSecond();
// Pulses since boot, wrapping at 65536; the difference of two readings counts pulses between them.
uint16_t pulseCount();

}  // namespace wheel_speed
