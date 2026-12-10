// Rear sonar fault: echo line that never rises is a miss, a rising echo is not.
#include "Arduino.h"
#include "settings.h"
#include "sonar.h"
#include "status_frame.h"
#include <avr/io.h>
#include <stdio.h>
volatile uint8_t PINB, PCMSK0, PCICR, PCIFR;
uint32_t g_micros, g_millis;
SerialMock Serial;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
static const uint8_t REAR = _BV(PB3);
enum Echo { NONE, RISE_ONLY, PULSE_US_1160, PULSE_US_38000 };
static void edge(bool high) { PINB = high ? REAR : 0; PCINT0_vect(); }
// One 60 ms reading cycle; the service call comes one tick after the trigger, as in the sketch.
static void reading(Echo e) {
  g_millis += 60; g_micros += 60000;
  sonar::fire(SONAR_REAR);
  if (e != NONE) { g_micros += 300; edge(true); }
  if (e == PULSE_US_1160) { g_micros += 1160; edge(false); }
  if (e == PULSE_US_38000) { g_micros += 38000; edge(false); }
  g_millis += (e == RISE_ONLY || e == PULSE_US_38000) ? 36 : 10;
  sonar::service(g_millis);
  CHECK(!sonar::busy());
  PINB = 0;  // the sensor's own pulse ends on its own; nobody is listening any more
}
int main() {
  sonar::begin();
  CHECK(pinModes()[PIN_SONAR_REAR_ECHO] == INPUT_PULLUP);  // an unplugged Echo wire must read steady, not float
  for (int i = 0; i < 4; i++) { reading(NONE); CHECK(!sonar::notAnswering()); }
  reading(NONE);
  CHECK(sonar::notAnswering());                       // fifth silent reading
  CHECK(sonar::notAnswering(SONAR_REAR) && !sonar::notAnswering(SONAR_FRONT));   // per sensor, for the console
  CHECK(sonar::distanceCm(SONAR_REAR) == DISTANCE_NONE);
  reading(RISE_ONLY);                                 // echo rose, nothing came back: sensor is alive
  CHECK(!sonar::notAnswering());
  CHECK(sonar::distanceCm(SONAR_REAR) == DISTANCE_NONE);
  for (int i = 0; i < 5; i++) reading(NONE);
  CHECK(sonar::notAnswering());
  reading(PULSE_US_1160);                             // first answering reading clears it
  CHECK(!sonar::notAnswering());
  CHECK(sonar::distanceCm(SONAR_REAR) == 20);
  for (int i = 0; i < 10; i++) { reading(PULSE_US_38000); CHECK(!sonar::notAnswering()); }   // empty space
  CHECK(sonar::distanceCm(SONAR_REAR) == DISTANCE_NONE);
  for (int i = 0; i < 4; i++) reading(NONE);
  reading(PULSE_US_1160);
  for (int i = 0; i < 4; i++) reading(NONE);
  CHECK(!sonar::notAnswering() && !sonar::notAnswering(SONAR_REAR));   // misses must be consecutive
  for (int i = 0; i < 5; i++) reading(NONE);
  CHECK(sonar::notAnswering());
  sonar::invalidate(SONAR_REAR);                      // out of R: the sensor is not in use, no fault to show
  CHECK(!sonar::notAnswering());
  // sensors in use take turns, starting after the last one fired; none in use gives SONAR_COUNT
  { bool both[SONAR_COUNT] = {true, true}, rearOnly[SONAR_COUNT] = {true, false}, frontOnly[SONAR_COUNT] = {false, true}, none[SONAR_COUNT] = {false, false};
    CHECK(sonar::nextInUse(both, SONAR_FRONT) == SONAR_REAR && sonar::nextInUse(both, SONAR_REAR) == SONAR_FRONT);
    CHECK(sonar::nextInUse(rearOnly, SONAR_FRONT) == SONAR_REAR && sonar::nextInUse(rearOnly, SONAR_REAR) == SONAR_REAR);
    CHECK(sonar::nextInUse(frontOnly, SONAR_FRONT) == SONAR_FRONT && sonar::nextInUse(frontOnly, SONAR_REAR) == SONAR_FRONT);
    CHECK(sonar::nextInUse(none, SONAR_FRONT) == SONAR_COUNT && sonar::nextInUse(none, SONAR_REAR) == SONAR_COUNT); }
  printf("sonar: %s\n", fails ? "FAILED" : "ok");
  return fails;
}
