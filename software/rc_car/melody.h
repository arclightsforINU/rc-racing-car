// Plays the melodies (settings.h) on the buzzer without blocking: each call
// starts at most one note, and tone() with a duration returns at once.
#pragma once
#include <Arduino.h>

namespace melody {

enum Tune : uint8_t {
  TUNE_NONE,  // "no new tune"
  TUNE_WELCOME,
  TUNE_DENIED,
  TUNE_LOCKED,
  TUNE_GOODBYE,
  TUNE_GREET,
  TUNE_IGNITION_ON,
  TUNE_IGNITION_OFF,
  TUNE_COUNT,
};

// Call every tick. A new tune replaces a melody in progress. While `allowed` is
// false (the car's own beeps own the buzzer) a melody in progress is cut off and
// a new tune is dropped, not kept for later.
void update(Tune tune, bool allowed, uint32_t now);

}  // namespace melody
