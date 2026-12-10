// Logic supply voltage (Vcc), measured with no wiring: the ADC reads the chip's internal 1.1 V
// bandgap with Vcc as its reference, so the reading falls as Vcc rises. A sagging AA pack or USB
// supply shows here before the board browns out.
#pragma once
#include <Arduino.h>

namespace supply {

// Call every tick, before the console; measures on the first call and then once per VCC_PERIOD_MS.
void service(uint32_t now);
uint16_t millivolts();
// Increases with every measurement, wrapping; the console prints a line when it changes.
uint16_t measurements();

}  // namespace supply
