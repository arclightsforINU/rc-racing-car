#include "buzzer.h"

#include "settings.h"

namespace {

bool timed = false;
uint32_t endMs = 0;

}  // namespace

namespace buzzer {

void play(uint16_t hz, uint16_t ms, uint32_t now) {
  tone(PIN_BUZZER, hz);
  timed = ms > 0;
  endMs = now + ms;
}

void stop() {
  noTone(PIN_BUZZER);
  timed = false;
}

void service(uint32_t now) {
  if (timed && static_cast<int32_t>(now - endMs) >= 0) stop();
}

}  // namespace buzzer
