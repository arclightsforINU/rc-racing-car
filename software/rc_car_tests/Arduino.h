#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <deque>
#include <vector>
#include <avr/io.h>
#include <avr/pgmspace.h>
struct __FlashStringHelper;
#define F(s) (reinterpret_cast<const __FlashStringHelper*>(s))
enum { DEC = 10, HEX = 16 };
struct SerialMock {
  std::deque<uint8_t> rx; std::vector<uint8_t> tx; int room = 64;
  int available() { return rx.size(); }
  int read() { uint8_t b = rx.front(); rx.pop_front(); return b; }
  int availableForWrite() { return room; }
  void write(const uint8_t* p, size_t n) { tx.insert(tx.end(), p, p + n); }
  void begin(unsigned long) {}
  void print(const __FlashStringHelper* s) { write(reinterpret_cast<const uint8_t*>(s), strlen(reinterpret_cast<const char*>(s))); }
  void print(int v) { char b[16]; int n = snprintf(b, sizeof b, "%d", v); write(reinterpret_cast<uint8_t*>(b), n); }
  void print(unsigned v, int base) { char b[16]; int n = snprintf(b, sizeof b, base == HEX ? "%X" : "%u", v); write(reinterpret_cast<uint8_t*>(b), n); }
};
extern SerialMock Serial;
enum { A0=14, A1, A2 };
#include <stdlib.h>
#include <math.h>
#ifndef min
#define min(a,b) ((a)<(b)?(a):(b))
#define max(a,b) ((a)>(b)?(a):(b))
#define constrain(x,lo,hi) ((x)<(lo)?(lo):((x)>(hi)?(hi):(x)))
#endif
extern int g_analog;
// Each analog pin can be given its own reading (-1: g_analog, as every other pin); the last pin read is kept.
inline int& pinReading(int pin) { static int v[A2 - A0 + 1] = {-1, -1, -1}; return v[pin - A0]; }
inline int& lastAnalogPin() { static int v = -1; return v; }
inline int analogRead(int pin) { lastAnalogPin() = pin; return pinReading(pin) >= 0 ? pinReading(pin) : g_analog; }
// Stand-ins for what sonar.cpp touches (defined in sonar_test.cpp, which is the only user).
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
extern uint32_t g_micros, g_millis;
static inline uint32_t micros() { return g_micros; }
static inline uint32_t millis() { return g_millis; }
// One table for the whole test program: the static inside an inline function is shared by every file.
inline uint8_t* pinModes() { static uint8_t modes[32]; return modes; }
static inline void pinMode(int pin, int mode) { pinModes()[pin] = mode; }
// Last value written to each pin by digitalWrite() / analogWrite().
inline uint8_t* pinLevels() { static uint8_t levels[32]; return levels; }
inline uint8_t* pinPwm() { static uint8_t pwm[32]; return pwm; }
// LOW -> HIGH writes on each pin, counted: the simulator (software/rc_car_sim) sees every sonar trigger pulse.
inline uint32_t* pinRises() { static uint32_t rises[32]; return rises; }
static inline void digitalWrite(int pin, int v) {
  if (v == HIGH && pinLevels()[pin] != HIGH) pinRises()[pin]++;
  pinLevels()[pin] = v;
}
// What wheel_speed.cpp touches; the simulated car has no wheel speed sensor (HAS_WHEEL_SPEED).
#define RISING 3
static inline int digitalPinToInterrupt(int pin) { return pin == 2 ? 0 : -1; }
static inline void attachInterrupt(int, void (*)(), int) {}
static inline void delayMicroseconds(unsigned us) { delayedUs() += us; }
static inline void analogWrite(int pin, int v) { pinPwm()[pin] = v; }
// Every tone() and noTone() call, in order, with the millis() value at the call (noTone: hz 0, ms 0).
struct ToneCall { uint32_t atMs; int pin; unsigned hz; unsigned long ms; };
inline std::vector<ToneCall>& toneLog() { static std::vector<ToneCall> log; return log; }
static inline void tone(uint8_t pin, unsigned hz, unsigned long ms = 0) { toneLog().push_back({g_millis, pin, hz, ms}); }
static inline void noTone(uint8_t pin) { toneLog().push_back({g_millis, pin, 0, 0}); }
