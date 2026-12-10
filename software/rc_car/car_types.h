// Types shared between the drive and accessory modules.
#pragma once
#include <Arduino.h>

// Values match the gear byte of the status frame.
enum Gear : uint8_t { GEAR_R, GEAR_P, GEAR_1, GEAR_2, GEAR_3, GEAR_COUNT };

// What holds the output cap at its current value. The numbers are on the wire
// (low nibble of the detail byte, status_frame.h) and shared with the laptop's
// carlink/car_state.py Limit: never renumber.
enum Limit : uint8_t {
  LIMIT_NOT_REPORTED,  // never sent by this sketch
  LIMIT_LINK_LOST,
  LIMIT_ARMING,
  LIMIT_IGNITION_OFF,
  LIMIT_TIME_STOP,
  LIMIT_PARK,
  LIMIT_REAR_STOP,
  LIMIT_THROTTLE_HELD,
  LIMIT_POT,           // the gear's share of a max output the potentiometer set below 100 %
  LIMIT_GEAR,          // the gear's share with the potentiometer fully up
  LIMIT_FRONT_OBSTACLE,  // stage 2: the front distance, FRONT_SLOW_CM down to FRONT_STOP_CM
  LIMIT_FRONT_FAULT,     // stage 2: the front sonar is not answering, first gear's share at most
};

// Sign-in event announced by the laptop (cue frame, wheel_link.h). The numbers
// are on the wire (low nibble of cue frame byte 2) and shared with the laptop
// side: never renumber.
enum Cue : uint8_t {
  CUE_NONE,  // never sent; "no new cue" inside the sketch
  CUE_WELCOME,
  CUE_DENIED,
  CUE_LOCKED,
  CUE_GOODBYE,
  CUE_GREET,   // a registered person was recognised in front of the camera; not signed in
  CUE_COUNT,
};

// Part under test in the circuit check (test frame, wheel_link.h). The numbers are on the
// wire (byte 2 of the test frame) and shared with the laptop side: never renumber.
enum TestPart : uint8_t {
  TEST_NONE,  // test mode with every output at rest: the sensor readout only
  TEST_HEADLIGHT,
  TEST_TAIL,
  TEST_TURN_LEFT,
  TEST_TURN_RIGHT,
  TEST_REVERSE_LIGHT,
  TEST_BUZZER,
  TEST_STEER,
  TEST_WIPER,
  TEST_ESC,
  TEST_LCD,
  TEST_PART_COUNT,
};

constexpr uint8_t CUE_NAME_CHARS = 8;  // wire format: the name field of the cue frame

struct CueEvent {
  Cue cue = CUE_NONE;
  char name[CUE_NAME_CHARS + 1] = {};  // NUL-terminated; may be empty
};

// What the circuit check commands: `active` while test frames keep arriving (as the link
// sees them), and after the circuit check has accepted them (as the outputs see them).
struct TestState {
  bool active = false;
  TestPart part = TEST_NONE;
  uint8_t level = 0;  // 0..100, meaning depends on the part
};

// One tick's worth of driver input, already neutral while the link is down.
struct Inputs {
  bool linkAlive = false;
  uint8_t accel = 0;    // percent after the pedal curve
  uint8_t brake = 0;
  int8_t steer = 0;     // -100 left .. 100 right, after the centre deadband
  uint32_t held = 0;    // wheel_link.h bit masks
  uint32_t pressed = 0; // newly held since the last tick
  CueEvent cue;         // new cue since the last tick; cue.cue is CUE_NONE if none
  TestState test;       // circuit check commanded and accepted this tick; every output obeys it
};

struct DriveState {
  Gear gear = GEAR_P;
  bool ignitionOn = false;
  int8_t output = 0;        // actual ESC output, -100..100 percent
  uint16_t runSeconds = 0;  // since ignition on
  bool timeWarn = false;
  bool timeStop = false;
  // Throttle output or wheel speed was non-zero within SHIFT_STOP_MS, so a car braking to a stop
  // stays "moving" until that long after the throttle was cut. Brake output does not count.
  bool moving = false;
  // Stage 2: the front brake pulse has fired; set until the way ahead is clear or the gear is not a forward one.
  bool emergencyBrake = false;
  Limit limit = LIMIT_ARMING;  // owner of the lowest cap; ties go to the first in drive.cpp's CAPS
  uint8_t maxOutputPct = 100;  // set by the potentiometer, 0..100 in MAX_OUTPUT_STEP_PCT steps
};

struct AccessoryState {
  bool headlights = false;
  bool highBeam = false;
  bool left = false;        // instantaneous lamp output
  bool right = false;
  bool hazard = false;      // hazard mode active
  bool reverseLight = false;
  bool brakeLight = false;
  uint8_t lightMode = 0;    // headlight mode: 0 off, 1 on, 2 auto
  uint8_t wiperMode = 0;    // 0 off, 1 intermittent, 2 continuous
  uint8_t face = 6;         // priority number 1..6, 7 = sign-in message
};
