// Car -> laptop status frame (24 bytes, every 50 ms, little-endian):
//   0-1   A5 5A                      start marker
//   2     sequence                   0..255, wraps
//   3     gear                       0 R, 1 P, 2 first, 3 second, 4 third
//   4-5   status bits                u16, bit numbers in StatusBit below
//   6     wiper and max output       bits 0-1 wiper (0 off, 1 intermittent, 2 continuous),
//                                    bits 2-7 the max output the potentiometer sets, in MAX_OUTPUT_STEP_PCT
//                                    steps, + 1 (0 = not reported; 100 % / 2 + 1 = 51 fits the six bits)
//   7     actual output              int8, -100..100 percent of ESC range
//   8     steering                   int8, -100..100, wheel demand after the centre deadband
//   9     face                       priority number 1..6, or 7 while a sign-in message is on the LCD
//   10-11 speed                      u16 cm/s (0 without wheel speed)
//   12-13 front distance             u16 cm, 65535 = none
//   14-15 rear distance              u16 cm, 65535 = not measured or out of range
//   16-17 battery                    u16 mV, 0 = not measured
//   18    detail                     bits 0-3 limit holding the output cap (Limit in car_types.h:
//                                    0 not reported, 1 link lost, 2 arming, 3 ignition off, 4 time stop,
//                                    5 park, 6 rear stop, 7 throttle held, 8 pot, 9 gear,
//                                    10 front obstacle, 11 front sonar fault),
//                                    bits 4-5 headlight mode + 1 (1 off, 2 on, 3 auto; 0 not reported),
//                                    bit 6 front sonar fitted, bit 7 wheel speed sensor fitted
//                                    (HAS_FRONT_SONAR, HAS_WHEEL_SPEED in settings.h)
//   19-20 run time                   u16 seconds since ignition on
//   21    check                      XOR of bytes 2..20
//   22-23 5A A5                      end marker
#pragma once
#include <Arduino.h>

#include "car_types.h"

// Bit numbers in the status bits word. Left/right carry the lamp's instantaneous
// output (they follow the blinking); hazard means hazard mode is active.
enum StatusBit : uint8_t {
  ST_IGNITION = 0,
  ST_BRAKE_LIGHT,     // brake light at full: brake pedal pressed or the front emergency brake
  ST_HEADLIGHT,       // headlights on at any level
  ST_HIGH_BEAM,       // high beam held
  ST_LEFT,
  ST_RIGHT,
  ST_HAZARD,
  ST_REVERSE_LIGHT,
  ST_LINK_LOST,
  ST_EMERGENCY_BRAKE,  // stage 2: DriveState::emergencyBrake; always 0 in stage 1
  ST_SCHOOL_ZONE,      // not set by this sketch: no sensor for it
  ST_BATTERY_WARN,     // not set by this sketch: the battery is not measured (byte 16-17 is 0)
  ST_BATTERY_STOP,     // not set by this sketch
  ST_TIME_WARN,
  ST_TIME_STOP,
  ST_SENSOR_FAULT,     // a sonar is not answering (its echo line never rises); distance stays none
};

constexpr uint16_t statusBit(StatusBit bit, bool on) { return on ? (1U << bit) : 0; }

constexpr uint16_t DISTANCE_NONE = 0xFFFF;

struct StatusReport {
  uint8_t gear;
  uint16_t bits;
  uint8_t wiper;
  int8_t output;
  int8_t steering;
  uint8_t face;
  uint16_t speedCmPerS;
  uint16_t frontCm;
  uint16_t rearCm;
  uint16_t batteryMv;
  Limit limit;
  uint8_t lightMode;  // AccessoryState::lightMode, 0 off, 1 on, 2 auto
  uint16_t runSeconds;
  uint8_t maxOutputPct;  // DriveState::maxOutputPct
  bool hasFrontSonar;
  bool hasWheelSpeed;
};

// Sends one frame if the serial buffer has room for all of it (never blocks).
// The sequence number advances on every call, so a skipped frame shows as a gap.
void sendStatusFrame(const StatusReport& report);
