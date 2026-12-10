// Laptop -> car control frame (14 bytes, every 20 ms, little-endian):
//   AA 55 | steer u16 | brake u16 | accel u16 | buttons u16 | dpad u16 | 55 AA
//   steer  0 = full left, 32768 = centre, 65535 = full right
//   brake, accel  0 = released, 65535 = fully pressed
//   buttons  bit (n - 1) = wheel button n (paddles are 1 and 2, centre is 13)
//   dpad  hundredths of a degree clockwise from up (0, 9000, 18000, 27000);
//         0xFFFF = centred; diagonals are not used by the car
//
// Laptop -> car cue frame (14 bytes, read by the same sliding window; only control
// frames keep the link alive):
//   AA 56 | cue+seq u8 | name 8 bytes | check u8 | 55 AA
//   cue+seq  low nibble: Cue in car_types.h, 1..5; high nibble: seq 0..15, counts up
//            by one per new cue and wraps 15 -> 0
//   name     up to 8 ASCII characters 0x20..0x7E, padded with 0x00 (may be empty); any
//            other byte value makes the frame invalid; the name ends at the first 0x00
//   check    XOR of bytes 2..10
// A frame with a bad check, an unknown cue or a bad name byte is ignored. The laptop
// sends each cue three times, so a frame lost over Bluetooth does not lose the cue.
// The car acts on a cue when its seq differs from the last one it accepted; the first
// cue after boot or after a link drop always counts as new.
//
// Laptop -> car test frame (14 bytes, same window; the circuit check, sent every link tick
// next to the control frames; like a cue frame it does not keep the link alive):
//   AA 57 | part u8 | level u8 | 7 zero bytes | check u8 | 55 AA
//   part   TestPart in car_types.h, 0..10
//   level  0..100; what it means depends on the part (settings.h, circuit_check.h)
//   check  XOR of bytes 2..10
// A frame with a bad check, an unknown part, a level above 100 or a non-zero filler byte
// is ignored. The car follows the latest test frame for LINK_TIMEOUT_MS.
#pragma once
#include <Arduino.h>

#include "car_types.h"

constexpr uint32_t button(uint8_t n) { return 1UL << (n - 1); }

// One bit per input the car acts on. Wheel buttons use bits 0..12, the d-pad
// directions bits 16..18.
constexpr uint32_t BTN_PADDLE_DOWN = button(1);   // left paddle: gear down
constexpr uint32_t BTN_PADDLE_UP   = button(2);   // right paddle: gear up
constexpr uint32_t BTN_HEADLIGHT   = button(3);
constexpr uint32_t BTN_WIPER       = button(4);
constexpr uint32_t BTN_HAZARD      = button(5);
constexpr uint32_t BTN_HORN        = button(6);  // held: the buzzer sounds the horn
constexpr uint32_t BTN_IGNITION    = button(13);
constexpr uint32_t DPAD_UP         = 1UL << 16;
constexpr uint32_t DPAD_RIGHT      = 1UL << 17;
constexpr uint32_t DPAD_LEFT       = 1UL << 18;

struct Controls {
  uint16_t steer = 32768;
  uint16_t brake = 0;
  uint16_t accel = 0;
  uint32_t held = 0;
};

class WheelLink {
 public:
  void begin();
  void poll(uint32_t now);  // drain the serial buffer and update link state

  // True while a valid frame arrived within LINK_TIMEOUT_MS. Never true before
  // the first frame.
  bool alive() const { return alive_; }
  // Latest inputs; neutral (centre, pedals released, nothing held) while the link is down.
  const Controls& controls() const { return controls_; }
  // Inputs that went from released to held since the last call. Anything held
  // when the link comes up counts as already held.
  uint32_t takePressed();
  // The cue received since the last call (cue is CUE_NONE if there is none). A newer
  // cue replaces an untaken one.
  CueEvent takeCue();
  // The latest test frame while one arrived within LINK_TIMEOUT_MS (active is false otherwise).
  // Not yet checked against ignition, gear or the control link: circuit_check.h does that.
  TestState testCommand() const { return test_; }

 private:
  void feed(uint8_t b, uint32_t now);
  void acceptControl(const uint8_t* f, uint32_t now);
  void acceptCue(const uint8_t* f, uint32_t now);
  void acceptTest(const uint8_t* f, uint32_t now);

  uint8_t window_[14] = {};
  Controls controls_;
  uint32_t previousHeld_ = UINT32_MAX;
  uint32_t pressed_ = 0;
  uint32_t lastFrameMs_ = 0;
  bool alive_ = false;
  CueEvent pendingCue_;
  uint8_t lastCueSeq_ = 0;  // 0..15
  bool haveCueSeq_ = false;
  TestState test_;
  uint32_t lastTestMs_ = 0;
};
