// Logic supply measurement: the ADC is pointed at the 1.1 V bandgap, given the settling time, and the
// first conversion is thrown away; one measurement per VCC_PERIOD_MS; the pot's channel is read afterwards.
#include "Arduino.h"
#include "settings.h"
#include "supply.h"
#include <avr/io.h>
#include <stdio.h>
#include <stdlib.h>
uint32_t g_micros, g_millis;
int g_analog = 1023;
SerialMock Serial;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)

// A chip whose supply is `vccMv`: the bandgap reads 1.1 V * 1023 / Vcc, but only once the input has been
// the bandgap for 1 ms, and not on the first conversion after the switch.
static int vccMv = 5000;
static int conversions = 0, conversionsSinceMux = 0;
static uint32_t muxWrittenAt = 0;
static uint8_t lastMux = 0;
static void convert() {
  conversions++;
  const uint8_t BANDGAP = _BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
  if (ADMUX != lastMux || admuxWrittenAtUs() != muxWrittenAt) { conversionsSinceMux = 0; lastMux = ADMUX; muxWrittenAt = admuxWrittenAtUs(); }
  bool settled = delayedUs() - admuxWrittenAtUs() >= 1000;
  bool first = conversionsSinceMux++ == 0;
  adcResult() = (ADMUX == BANDGAP && settled && !first) ? 1100L * 1023 / vccMv : 1023;   // anything else reads wrong
}
static int diff(int a, int b) { return abs(a - b); }

int main() {
  adcHook() = convert;
  uint32_t now = 100000;
  CHECK(supply::measurements() == 0);
  supply::service(now);
  CHECK(supply::measurements() == 1);
  CHECK(diff(supply::millivolts(), 5000) <= 25);            // the 8-bit-ish ADC step is 0.5 %
  CHECK(conversions == 2);                                  // one thrown away
  CHECK(delayedUs() >= VCC_SETTLE_US);
  CHECK(lastAnalogPin() == PIN_POT);                        // the pot's channel is selected again at once
  vccMv = 4200;
  for (int ms = 10; ms < VCC_PERIOD_MS; ms += 10) supply::service(now + ms);
  CHECK(supply::measurements() == 1 && diff(supply::millivolts(), 5000) <= 25);   // no new measurement before the period is over
  supply::service(now + VCC_PERIOD_MS);
  CHECK(supply::measurements() == 2 && diff(supply::millivolts(), 4200) <= 25);
  vccMv = 3300;
  supply::service(now + 2 * VCC_PERIOD_MS - 10);
  CHECK(supply::measurements() == 2);
  supply::service(now + 2 * VCC_PERIOD_MS);
  CHECK(supply::measurements() == 3 && diff(supply::millivolts(), 3300) <= 25);
  // a late tick measures once, not once per missed period
  supply::service(now + 10 * VCC_PERIOD_MS);
  CHECK(supply::measurements() == 4);
  supply::service(now + 10 * VCC_PERIOD_MS + 10);
  CHECK(supply::measurements() == 4);
  // a reading of 0 (a broken ADC) must not divide by zero
  adcHook() = [] { adcResult() = 0; };
  supply::service(now + 20 * VCC_PERIOD_MS);
  CHECK(supply::measurements() == 5 && supply::millivolts() == 65535);   // clamped, not wrapped
  printf("supply: %s\n", fails ? "FAILED" : "ok");
  return fails;
}
