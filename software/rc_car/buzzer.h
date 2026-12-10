// The buzzer on PIN_BUZZER. Every sound is a steady tone() that service() ends on time; the
// core's tone() with a duration is never used. Its end-of-tone interrupt calls noTone(), and when
// that lands inside a tone() call for the next sound (a melody without rests starts each note as
// the last one ends) the core forgets the pin while the timer runs on. The end of that tone then
// calls digitalWrite(255, 0), which clears bits at an address read past the end of the core's pin
// tables: anywhere in RAM, depending on the build (Arduino AVR core 1.8.x, Tone.cpp).
#pragma once
#include <Arduino.h>

namespace buzzer {

// Sounds `hz` for `ms` (0 = until stop()), replacing any sound in progress.
void play(uint16_t hz, uint16_t ms, uint32_t now);
void stop();
// Call every tick: ends a timed sound once its time is up.
void service(uint32_t now);

}  // namespace buzzer
