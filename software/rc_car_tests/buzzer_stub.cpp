// Stand-in for software/rc_car/buzzer.cpp in the accessory tests: each sound is logged as the tone()
// call it stands for, duration included (toneLog() in Arduino.h). buzzer_test.cpp tests the real module.
#include "Arduino.h"
#include "buzzer.h"
#include "settings.h"

namespace buzzer {
void play(uint16_t hz, uint16_t ms, uint32_t) { tone(PIN_BUZZER, hz, ms); }
void stop() { noTone(PIN_BUZZER); }
void service(uint32_t) {}
}  // namespace buzzer
