// The buzzer: every sound is a steady tone() that service() ends on time; tone() is never given a
// duration, because the core's end-of-tone interrupt races the next tone() call (buzzer.h).
// usage: buzzer <scenario>
#include "Arduino.h"
#include "buzzer.h"
#include "melody.h"
#include "settings.h"
#include <stdio.h>
#include <string.h>
uint32_t g_micros, g_millis;
int g_analog = 1023;
SerialMock Serial;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)

static std::vector<ToneCall>& log() { return toneLog(); }
static bool isTone(const ToneCall& c, uint32_t at, unsigned hz) { return c.atMs == at && c.pin == PIN_BUZZER && c.hz == hz && c.ms == 0; }
static bool isNoTone(const ToneCall& c, uint32_t at) { return c.atMs == at && c.pin == PIN_BUZZER && c.hz == 0 && c.ms == 0; }
static bool noDurations() {
  for (const ToneCall& c : log()) if (c.ms != 0) return false;
  return true;
}
// The stand-ins stamp each call with g_millis.
static void play(uint16_t hz, uint16_t ms, uint32_t now) { g_millis = now; buzzer::play(hz, ms, now); }
static void service(uint32_t now) { g_millis = now; buzzer::service(now); }
// One 10 ms tick in car.cpp's order: the melody (inside accessories::update), then buzzer::service().
static void tick(melody::Tune tune = melody::TUNE_NONE) {
  g_millis += 10;
  melody::update(tune, true, g_millis);
  buzzer::service(g_millis);
}

// The ignition melody has no rests: each note starts on the tick the last one ends.
static void gapless_melody() {
  g_millis = 1000;
  tick(melody::TUNE_IGNITION_ON);
  uint32_t t = g_millis;
  for (int i = 0; i < 60; i++) tick();
  CHECK(noDurations());
  CHECK(log().size() == 5);
  if (log().size() != 5) return;
  CHECK(isTone(log()[0], t, MELODY_IGNITION_ON[0].hz) && isTone(log()[1], t + 80, MELODY_IGNITION_ON[1].hz) &&
        isTone(log()[2], t + 160, MELODY_IGNITION_ON[2].hz) && isTone(log()[3], t + 240, MELODY_IGNITION_ON[3].hz));
  CHECK(isNoTone(log()[4], t + 440));  // the last note ends on time
}

static void timed_sound_ends() {
  play(1000, 100, 0);
  service(90);
  CHECK(log().size() == 1 && isTone(log()[0], 0, 1000));
  service(100);
  CHECK(log().size() == 2 && isNoTone(log()[1], 100));
  service(200);
  CHECK(log().size() == 2);  // stopped once
}

static void steady_sound_lasts() {
  play(1000, 0, 0);
  service(60000);
  CHECK(log().size() == 1 && isTone(log()[0], 0, 1000));
  buzzer::stop();
  CHECK(log().size() == 2 && isNoTone(log()[1], 60000));
}

static void replacement_sets_the_end() {
  play(1000, 100, 0);
  play(2000, 300, 50);
  service(100);
  CHECK(log().size() == 2);  // the first sound's end no longer applies
  service(350);
  CHECK(log().size() == 3 && isNoTone(log()[2], 350));
  play(1000, 100, 400);
  play(1500, 0, 450);  // a steady sound replaces a timed one
  service(1000);
  CHECK(log().size() == 5);
}

static void late_service() {
  play(1000, 100, 0);
  service(130);  // a late tick still ends it
  CHECK(log().size() == 2 && isNoTone(log()[1], 130));
}

int main(int argc, char** argv) {
  const char* name = argc > 1 ? argv[1] : "";
  struct { const char* name; void (*run)(); } scenarios[] = {
      {"gapless_melody", gapless_melody}, {"timed_sound_ends", timed_sound_ends},
      {"steady_sound_lasts", steady_sound_lasts}, {"replacement_sets_the_end", replacement_sets_the_end},
      {"late_service", late_service},
  };
  for (auto& s : scenarios) {
    if (strcmp(s.name, name)) continue;
    s.run();
    printf("buzzer %s: %s\n", name, fails ? "FAILED" : "ok");
    return fails;
  }
  printf("buzzer %s: FAILED (no such scenario)\n", name);
  return 1;
}
