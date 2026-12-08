#include "supply.h"

#include <avr/io.h>

#include "period.h"
#include "settings.h"

namespace {

// Vcc reference, input channel 14 (1.1 V bandgap).
constexpr uint8_t ADMUX_BANDGAP = _BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);

Period period(VCC_PERIOD_MS);
uint16_t volts = 0;
uint16_t count = 0;

uint16_t convert() {
  ADCSRA |= _BV(ADSC);
  while (ADCSRA & _BV(ADSC)) {
  }
  return ADC;
}

// analogRead() selects its own input every time, so nothing is undone afterwards. The bandgap
// needs VCC_SETTLE_US after the switch and the first conversion is thrown away. A throw-away
// read of the pot's channel follows, so that the charge left from the 1.1 V input does not
// disturb the next real reading of the high-impedance pot.
void measure() {
  ADMUX = ADMUX_BANDGAP;
  delayMicroseconds(VCC_SETTLE_US);
  convert();
  uint16_t reading = convert();  // a variable: max() is a macro and would convert twice
  uint32_t mv = static_cast<uint32_t>(BANDGAP_MV) * 1023 / max(reading, static_cast<uint16_t>(1));
  volts = min(mv, static_cast<uint32_t>(UINT16_MAX));
  count++;
  analogRead(PIN_POT);
}

}  // namespace

namespace supply {

void service(uint32_t now) {
  if (period.due(now)) measure();
}

uint16_t millivolts() { return volts; }
uint16_t measurements() { return count; }

}  // namespace supply
