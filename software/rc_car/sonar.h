// HC-SR04 ranging without blocking: the echo width is timed by a pin-change
// interrupt. Both sensors share Trig (D8); only the channel being measured has
// its interrupt enabled. Both echo pins are on port B (D11 = PB3, D12 = PB4),
// so one PCINT0 handler serves them.
#pragma once
#include <Arduino.h>

enum SonarId : uint8_t { SONAR_REAR, SONAR_FRONT, SONAR_COUNT };

namespace sonar {

void begin();
bool busy();                    // a measurement is in flight
void fire(SonarId id);          // trigger and time one echo on this channel
void service(uint32_t now);     // collect the result or time out
void invalidate(SonarId id);    // mark "not measured"
// True while any sonar has missed SONAR_FAULT_MISSES readings in a row because
// its echo line never rose. An echo that rises but finds nothing is not a miss.
bool notAnswering();
bool notAnswering(SonarId id);  // the same for one sensor
// The sensor after `last` (wrapping) that is marked in use, SONAR_COUNT if none is: sensors in use take turns.
SonarId nextInUse(const bool (&inUse)[SONAR_COUNT], SonarId last);
uint16_t distanceCm(SonarId id);  // DISTANCE_NONE when not measured or out of range

}  // namespace sonar
