// Fixed-rate scheduler: due() is true once per period without drifting.
#pragma once
#include <Arduino.h>

class Period {
 public:
  explicit Period(uint16_t ms) : ms_(ms) {}

  bool due(uint32_t now) {
    if (static_cast<int32_t>(now - next_) < 0) return false;
    next_ += ms_;
    if (static_cast<int32_t>(now - next_) >= 0) next_ = now + ms_;  // fell behind: resync
    return true;
  }

 private:
  uint16_t ms_;
  uint32_t next_ = 0;
};
