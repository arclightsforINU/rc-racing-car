#include "wheel_speed.h"

#include <util/atomic.h>

#include "settings.h"

namespace {

volatile uint16_t pulses = 0;
volatile uint16_t pulsesTotal = 0;
uint16_t speed = 0;
uint32_t windowStartMs = 0;

void onPulse() {
  pulses++;
  pulsesTotal++;
}

}  // namespace

namespace wheel_speed {

void begin() {
  pinMode(PIN_WHEEL_SPEED, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_WHEEL_SPEED), onPulse, RISING);
  windowStartMs = millis();
}

void service(uint32_t now) {
  uint32_t elapsed = now - windowStartMs;
  if (elapsed < WHEEL_WINDOW_MS) return;
  uint16_t count;
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    count = pulses;
    pulses = 0;
  }
  windowStartMs = now;
  uint32_t mmPerS = static_cast<uint32_t>(count) * WHEEL_MM_PER_PULSE * 1000UL / elapsed;
  speed = mmPerS / 10;
}

uint16_t cmPerSecond() { return speed; }

uint16_t pulseCount() {
  uint16_t count;
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { count = pulsesTotal; }
  return count;
}

}  // namespace wheel_speed
