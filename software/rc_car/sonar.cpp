#include "sonar.h"

#include <util/atomic.h>

#include "settings.h"
#include "status_frame.h"

namespace {

struct Channel {
  uint8_t mask;
  volatile uint32_t riseUs;
  volatile uint16_t widthUs;  // at most 38 ms, fits
  volatile bool rising;
  volatile bool risen;  // echo line rose at least once since fire()
  volatile bool done;
  uint16_t cm;
  uint8_t misses;       // consecutive readings whose echo never rose
};

Channel channels[SONAR_COUNT] = {
    {_BV(PB3), 0, 0, false, false, false, DISTANCE_NONE, 0},  // rear, D11
    {_BV(PB4), 0, 0, false, false, false, DISTANCE_NONE, 0},  // front, D12
};
volatile uint8_t lastPins = 0;
uint8_t armed = SONAR_COUNT;  // SONAR_COUNT = idle
uint32_t firedMs = 0;

uint16_t widthToCm(uint16_t widthUs) {
  uint16_t cm = widthUs / 58;  // sound covers 1 cm out and back in 58 us
  return cm > SONAR_MAX_CM ? DISTANCE_NONE : cm;
}

}  // namespace

ISR(PCINT0_vect) {
  uint32_t t = micros();
  uint8_t pins = PINB;
  uint8_t changed = pins ^ lastPins;
  lastPins = pins;
  for (Channel& c : channels) {
    if (!(changed & c.mask)) continue;
    if (pins & c.mask) {
      c.riseUs = t;
      c.rising = true;
      c.risen = true;
      continue;
    }
    if (!c.rising) continue;  // a fall whose rise we never saw (armed mid-pulse)
    c.widthUs = static_cast<uint16_t>(t - c.riseUs);
    c.rising = false;
    c.done = true;
  }
}

namespace sonar {

void begin() {
  pinMode(PIN_SONAR_TRIG, OUTPUT);
  digitalWrite(PIN_SONAR_TRIG, LOW);
  // Pulled up so an unplugged Echo wire reads a steady high instead of floating: it never rises,
  // which is what notAnswering() looks for. A connected HC-SR04 drives the line either way.
  pinMode(PIN_SONAR_REAR_ECHO, INPUT_PULLUP);
  pinMode(PIN_SONAR_FRONT_ECHO, INPUT_PULLUP);
  PCICR |= _BV(PCIE0);
}

bool busy() { return armed != SONAR_COUNT; }

void fire(SonarId id) {
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    channels[id].rising = false;
    channels[id].risen = false;
    channels[id].done = false;
    lastPins = PINB;
    PCMSK0 = channels[id].mask;
    PCIFR = _BV(PCIF0);
  }
  armed = id;
  firedMs = millis();
  digitalWrite(PIN_SONAR_TRIG, HIGH);
  delayMicroseconds(10);  // datasheet trigger pulse
  digitalWrite(PIN_SONAR_TRIG, LOW);
}

void service(uint32_t now) {
  if (!busy()) return;
  Channel& c = channels[armed];
  bool done, risen;
  uint16_t width;
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    done = c.done;
    risen = c.risen;
    width = c.widthUs;
  }
  uint32_t elapsed = now - firedMs;
  bool silent = !risen && elapsed > SONAR_START_WINDOW_MS;
  if (!done && !silent && elapsed <= SONAR_TIMEOUT_MS) return;
  c.cm = done ? widthToCm(width) : DISTANCE_NONE;
  c.misses = risen ? 0 : min(c.misses + 1, SONAR_FAULT_MISSES);
  PCMSK0 = 0;
  armed = SONAR_COUNT;
}

// A sensor out of use has no reading and no fault: the fault bit speaks only for the sensor in use.
void invalidate(SonarId id) {
  channels[id].cm = DISTANCE_NONE;
  channels[id].misses = 0;
}

bool notAnswering(SonarId id) { return channels[id].misses >= SONAR_FAULT_MISSES; }

bool notAnswering() {
  for (uint8_t id = 0; id < SONAR_COUNT; id++) {
    if (notAnswering(static_cast<SonarId>(id))) return true;
  }
  return false;
}

SonarId nextInUse(const bool (&inUse)[SONAR_COUNT], SonarId last) {
  for (uint8_t step = 1; step <= SONAR_COUNT; step++) {
    SonarId id = static_cast<SonarId>((last + step) % SONAR_COUNT);
    if (inUse[id]) return id;
  }
  return SONAR_COUNT;
}

uint16_t distanceCm(SonarId id) { return channels[id].cm; }

}  // namespace sonar
