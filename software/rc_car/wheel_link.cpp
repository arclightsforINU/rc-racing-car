#include "wheel_link.h"

#include "settings.h"

namespace {

uint16_t word(const uint8_t* p) { return p[0] | (static_cast<uint16_t>(p[1]) << 8); }

// The frame has no checksum and its markers are short, so a window that
// straddles two frames can look valid. Values the wheel cannot produce expose it.
constexpr uint16_t BUTTON_MASK = 0x1FFF;  // WheelMonitor sends dwButtons & 0x1FFF: 13 buttons
constexpr uint16_t DPAD_CENTRED = 0xFFFF;
constexpr uint16_t DPAD_MAX_ANGLE = 35999;

bool plausible(uint16_t buttons, uint16_t dpad) {
  return (buttons & ~BUTTON_MASK) == 0 && (dpad == DPAD_CENTRED || dpad <= DPAD_MAX_ANGLE);
}

uint32_t dpadBit(uint16_t angle) {
  switch (angle) {
    case 0:     return DPAD_UP;
    case 9000:  return DPAD_RIGHT;
    case 27000: return DPAD_LEFT;
    default:    return 0;
  }
}

constexpr uint8_t MARKER_START = 0xAA;
constexpr uint8_t MARKER_END_FIRST = 0x55;
constexpr uint8_t MARKER_END_SECOND = 0xAA;
constexpr uint8_t TYPE_CONTROL = 0x55;  // second start byte
constexpr uint8_t TYPE_CUE = 0x56;
constexpr uint8_t TYPE_TEST = 0x57;
constexpr uint8_t TEST_PART_BYTE = 2;
constexpr uint8_t TEST_LEVEL_BYTE = 3;
constexpr uint8_t TEST_FILLER_FIRST = 4;
constexpr uint8_t TEST_CHECK_LAST = 10;
constexpr uint8_t TEST_CHECK_BYTE = 11;
constexpr uint8_t TEST_LEVEL_MAX = 100;
constexpr uint8_t CUE_BYTE = 2;       // low nibble cue, high nibble seq
constexpr uint8_t CUE_NIBBLE_MASK = 0x0F;
constexpr uint8_t CUE_SEQ_SHIFT = 4;
constexpr uint8_t CUE_NAME_FIRST = 3;
constexpr uint8_t CUE_CHECK_FIRST = 2;
constexpr uint8_t CUE_CHECK_LAST = 10;
constexpr uint8_t CUE_CHECK_BYTE = 11;
constexpr uint8_t NAME_PAD = 0x00;
constexpr uint8_t NAME_FIRST_CHAR = 0x20;
constexpr uint8_t NAME_LAST_CHAR = 0x7E;

bool validControl(const uint8_t* f) { return plausible(word(f + 8), word(f + 10)); }

Cue cueOf(const uint8_t* f) { return static_cast<Cue>(f[CUE_BYTE] & CUE_NIBBLE_MASK); }

bool nameByte(uint8_t b) { return b == NAME_PAD || (b >= NAME_FIRST_CHAR && b <= NAME_LAST_CHAR); }

bool validCue(const uint8_t* f) {
  uint8_t check = 0;
  for (uint8_t i = CUE_CHECK_FIRST; i <= CUE_CHECK_LAST; i++) check ^= f[i];
  if (check != f[CUE_CHECK_BYTE] || cueOf(f) == CUE_NONE || cueOf(f) >= CUE_COUNT) return false;
  for (uint8_t i = 0; i < CUE_NAME_CHARS; i++) {
    if (!nameByte(f[CUE_NAME_FIRST + i])) return false;
  }
  return true;
}

bool validTest(const uint8_t* f) {
  uint8_t check = 0;
  for (uint8_t i = CUE_CHECK_FIRST; i <= TEST_CHECK_LAST; i++) check ^= f[i];
  if (check != f[TEST_CHECK_BYTE] || f[TEST_PART_BYTE] >= TEST_PART_COUNT || f[TEST_LEVEL_BYTE] > TEST_LEVEL_MAX) return false;
  for (uint8_t i = TEST_FILLER_FIRST; i <= TEST_CHECK_LAST; i++) {
    if (f[i] != 0) return false;
  }
  return true;
}

}  // namespace

void WheelLink::begin() { Serial.begin(SERIAL_BAUD); }

void WheelLink::poll(uint32_t now) {
  while (Serial.available() > 0) feed(Serial.read(), now);
  test_.active = test_.active && now - lastTestMs_ <= LINK_TIMEOUT_MS;
  if (!alive_ || now - lastFrameMs_ <= LINK_TIMEOUT_MS) return;
  alive_ = false;
  controls_ = Controls();
  previousHeld_ = UINT32_MAX;
  pressed_ = 0;
  haveCueSeq_ = false;  // a restarted laptop program starts its seq counter again
}

uint32_t WheelLink::takePressed() {
  uint32_t p = pressed_;
  pressed_ = 0;
  return p;
}

CueEvent WheelLink::takeCue() {
  CueEvent e = pendingCue_;
  pendingCue_ = CueEvent();
  return e;
}

// A sliding window resynchronises on the next marker pair after any garbage
// instead of discarding a whole frame's worth of bytes.
void WheelLink::feed(uint8_t b, uint32_t now) {
  struct FrameType {
    uint8_t type;
    bool (*valid)(const uint8_t* f);
    void (WheelLink::*accept)(const uint8_t* f, uint32_t now);
  };
  static const FrameType TYPES[] = {
      {TYPE_CONTROL, validControl, &WheelLink::acceptControl},
      {TYPE_CUE, validCue, &WheelLink::acceptCue},
      {TYPE_TEST, validTest, &WheelLink::acceptTest},
  };
  memmove(window_, window_ + 1, sizeof(window_) - 1);
  window_[sizeof(window_) - 1] = b;
  bool framed = window_[0] == MARKER_START && window_[12] == MARKER_END_FIRST && window_[13] == MARKER_END_SECOND;
  if (!framed) return;
  for (const FrameType& t : TYPES) {
    if (window_[1] != t.type || !t.valid(window_)) continue;
    (this->*t.accept)(window_, now);
    memset(window_, 0, sizeof(window_));
    return;
  }
}

void WheelLink::acceptControl(const uint8_t* f, uint32_t now) {
  controls_.steer = word(f + 2);
  controls_.brake = word(f + 4);
  controls_.accel = word(f + 6);
  controls_.held = word(f + 8) | dpadBit(word(f + 10));
  pressed_ |= controls_.held & ~previousHeld_;
  previousHeld_ = controls_.held;
  lastFrameMs_ = now;
  alive_ = true;
}

void WheelLink::acceptCue(const uint8_t* f, uint32_t) {
  uint8_t seq = f[CUE_BYTE] >> CUE_SEQ_SHIFT;
  bool isNew = !haveCueSeq_ || seq != lastCueSeq_;
  haveCueSeq_ = true;
  lastCueSeq_ = seq;
  if (!isNew) return;
  pendingCue_ = CueEvent();
  pendingCue_.cue = cueOf(f);
  for (uint8_t i = 0; i < CUE_NAME_CHARS && f[CUE_NAME_FIRST + i] != NAME_PAD; i++) {
    pendingCue_.name[i] = f[CUE_NAME_FIRST + i];
  }
}

void WheelLink::acceptTest(const uint8_t* f, uint32_t now) {
  test_.active = true;
  test_.part = static_cast<TestPart>(f[TEST_PART_BYTE]);
  test_.level = f[TEST_LEVEL_BYTE];
  lastTestMs_ = now;
}
