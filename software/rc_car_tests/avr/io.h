#pragma once
#include <stdint.h>
#define _BV(b) (1 << (b))
#define PB3 3
#define PB4 4
#define PCIE0 0
#define PCIF0 0
#define PORF 0
#define EXTRF 1
#define BORF 2
#define WDRF 3
#define ISR(vector) void vector()
extern volatile uint8_t PINB, PCMSK0, PCICR, PCIFR;
// Total time spent in delayMicroseconds(), for tests that model a settling time.
inline uint32_t& delayedUs() { static uint32_t us; return us; }
// ADC as supply.cpp uses it. Starting a conversion calls adcHook(), which sets adcResult(); it
// completes at once. ADMUX remembers when it was last written, in delayedUs() terms.
#define REFS0 6
#define MUX1 1
#define MUX2 2
#define MUX3 3
#define ADSC 6
inline uint16_t& adcResult() { static uint16_t v; return v; }
inline void (*&adcHook())() { static void (*h)() = nullptr; return h; }
inline uint32_t& admuxWrittenAtUs() { static uint32_t us; return us; }
struct AdmuxRegister {
  uint8_t value = 0;
  AdmuxRegister& operator=(uint8_t v) { value = v; admuxWrittenAtUs() = delayedUs(); return *this; }
  operator uint8_t() const { return value; }
};
struct AdcsraRegister {
  uint8_t value = 0;
  AdcsraRegister& operator|=(uint8_t mask) {
    if (mask & _BV(ADSC)) adcHook()();
    value |= mask & ~_BV(ADSC);
    return *this;
  }
  operator uint8_t() const { return value; }
};
inline AdmuxRegister& admuxRegister() { static AdmuxRegister r; return r; }
inline AdcsraRegister& adcsraRegister() { static AdcsraRegister r; return r; }
#define ADMUX admuxRegister()
#define ADCSRA adcsraRegister()
#define ADC adcResult()
void PCINT0_vect();
