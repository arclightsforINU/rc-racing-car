#include "status_frame.h"

#include "settings.h"

namespace {
constexpr uint8_t FRAME_SIZE = 24;
constexpr uint8_t CHECK_FIRST = 2;
constexpr uint8_t CHECK_LAST = 20;
constexpr uint8_t DETAIL_LIGHT_SHIFT = 4;  // bits 4-5 of byte 18; value 0 is "not reported", so modes go +1
constexpr uint8_t DETAIL_FRONT_SONAR_SHIFT = 6;
constexpr uint8_t DETAIL_WHEEL_SPEED_SHIFT = 7;
constexpr uint8_t WIPER_MAX_OUTPUT_SHIFT = 2;  // byte 6 bits 2-7: steps + 1, so 0 stays "not reported"
static_assert(100 / MAX_OUTPUT_STEP_PCT + 1 < 64, "the max output in steps + 1 must fit the six bits of byte 6");
}  // namespace

void sendStatusFrame(const StatusReport& r) {
  static uint8_t sequence = 0;
  uint8_t f[FRAME_SIZE] = {
      0xA5, 0x5A,
      sequence++,
      r.gear,
      static_cast<uint8_t>(r.bits), static_cast<uint8_t>(r.bits >> 8),
      static_cast<uint8_t>(r.wiper | (r.maxOutputPct / MAX_OUTPUT_STEP_PCT + 1) << WIPER_MAX_OUTPUT_SHIFT),
      static_cast<uint8_t>(r.output),
      static_cast<uint8_t>(r.steering),
      r.face,
      static_cast<uint8_t>(r.speedCmPerS), static_cast<uint8_t>(r.speedCmPerS >> 8),
      static_cast<uint8_t>(r.frontCm), static_cast<uint8_t>(r.frontCm >> 8),
      static_cast<uint8_t>(r.rearCm), static_cast<uint8_t>(r.rearCm >> 8),
      static_cast<uint8_t>(r.batteryMv), static_cast<uint8_t>(r.batteryMv >> 8),
      static_cast<uint8_t>(r.limit | (r.lightMode + 1) << DETAIL_LIGHT_SHIFT |
                           r.hasFrontSonar << DETAIL_FRONT_SONAR_SHIFT | r.hasWheelSpeed << DETAIL_WHEEL_SPEED_SHIFT),
      static_cast<uint8_t>(r.runSeconds), static_cast<uint8_t>(r.runSeconds >> 8),
      0,
      0x5A, 0xA5,
  };
  for (uint8_t i = CHECK_FIRST; i <= CHECK_LAST; i++) f[21] ^= f[i];
  if (Serial.availableForWrite() < FRAME_SIZE) return;
  Serial.write(f, FRAME_SIZE);
}
