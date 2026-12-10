// usage: face <address|0> [flag_after_writes N | flag_on_probe | unplug | unplug_short | scan <stray address>]
// unplug: the backpack disappears after boot, then comes back; unplug_short: it is gone for less than
// LCD_PROBE_MISSES probes, twice; scan: with no backpack at the listed addresses, a device at <stray address>.
#include "Arduino.h"
#include "Wire.h"
#include "LiquidCrystal_I2C.h"
#include "face.h"
#include "settings.h"
#include <stdio.h>
#include <string.h>
#include <string>
std::set<int> g_present; int g_probeLast; TwoWire Wire; int g_lcdAddr = 0, g_lcdWrites = 0, g_flagAfterWrites = 0;
bool g_timeoutFlag = false, g_timeoutOnProbe = false;
uint32_t g_micros, g_millis;
char g_screen[2][17];
SerialMock Serial;
static int failsLiveness = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); failsLiveness++; } } while (0)
static std::string screen() { return std::string(g_screen[0], 16) + "|" + std::string(g_screen[1], 16); }
// refresh() every 10 ms for `ms`
static void run(int ms) { for (int i = 0; i < ms / 10; i++) { g_millis += 10; face::refresh(); } }
static const char* LOST_FACE = "  ( x )  ( x )  |      ....      ";
static const char* IDLE_FACE = "  ( o )  ( o )  |       __       ";

static int liveness(const char* mode) {
  g_present.insert(0x27);
  face::begin();
  face::show(FACE_LOST);
  g_millis = 5000;
  run(400);
  CHECK(screen() == LOST_FACE && !face::lcdSilent());
  if (!strcmp(mode, "unplug")) {
    int starts = lcdStarts();
    g_present.erase(0x27);
    memset(g_screen, '?', sizeof(g_screen));           // power is gone: the controller forgets what it showed
    run(LCD_PROBE_PERIOD_MS * (LCD_PROBE_MISSES - 1) - 100);
    CHECK(!face::lcdSilent());                       // fewer than LCD_PROBE_MISSES silent probes
    run(LCD_PROBE_PERIOD_MS + 200);
    CHECK(face::lcdSilent() && face::lcdAddress() == 0x27 && !face::lcdTimedOut());
    face::show(FACE_IDLE);
    int writes = g_lcdWrites;
    run(2000 - LCD_PROBE_PERIOD_MS);
    CHECK(g_lcdWrites == writes);                    // nothing is written to a backpack that does not answer
    CHECK(lcdStarts() == starts);
    g_present.insert(0x27);
    for (int i = 0; i < 200 && face::lcdSilent(); i++) run(10);
    CHECK(!face::lcdSilent());
    writes = g_lcdWrites;
    run(LCD_POWER_UP_MS - 10);                      // its controller is still powering up
    CHECK(lcdStarts() == starts && g_lcdWrites == writes);
    run(400);
    CHECK(lcdStarts() == starts + 1);
    CHECK(screen() == IDLE_FACE);                    // started again and redrawn in full
    face::show(FACE_LOST);
    run(400);
    CHECK(screen() == LOST_FACE);
  }
  if (!strcmp(mode, "unplug_short")) {
    int starts = lcdStarts();
    for (int round = 0; round < 3; round++) {        // gone for two probes only, so it is never silent
      g_present.erase(0x27);
      run(LCD_PROBE_PERIOD_MS * (LCD_PROBE_MISSES - 1) - 100);
      CHECK(!face::lcdSilent());
      g_present.insert(0x27);
      run(LCD_PROBE_PERIOD_MS + 100);
      CHECK(!face::lcdSilent());
    }
    int writes = g_lcdWrites;
    face::show(FACE_IDLE);
    run(400);
    CHECK(g_lcdWrites > writes && screen() == IDLE_FACE && lcdStarts() == starts);   // still writing, and never started again
  }
  printf("face %s: %s\n", mode, failsLiveness ? "FAILED" : "ok");
  return failsLiveness;
}

// No backpack at the listed addresses; `stray` answers (0 = nothing does).
static int scan(int stray) {
  if (stray) g_present.insert(stray);
  face::begin();
  CHECK(face::lcdAddress() == 0 && face::strayAddress() == stray && !face::lcdSilent());
  for (int i = 0; i < 300; i++) { g_millis += 10; face::refresh(); }
  CHECK(g_lcdWrites == 0);
  printf("face scan %d: %s\n", stray, failsLiveness ? "FAILED" : "ok");
  return failsLiveness;
}

int main(int argc, char** argv) {
  int want = atoi(argv[1]);            // 0 = no LCD
  const char* mode = argc > 2 ? argv[2] : "";
  int n = argc > 3 ? atoi(argv[3]) : 0;
  if (!strcmp(mode, "unplug") || !strcmp(mode, "unplug_short")) return liveness(mode);
  if (!strcmp(mode, "scan")) return scan(n);
  if (want) g_present.insert(want);
  if (!strcmp(mode, "flag_after_writes")) g_flagAfterWrites = n;
  if (!strcmp(mode, "flag_on_probe")) g_timeoutOnProbe = true;
  face::begin();
  face::show(FACE_LOST);
  for (int i = 0; i < 40; i++) face::refresh();
  int fails = 0;
  if (!strcmp(mode, "flag_after_writes")) {
    if (g_lcdWrites != n) { printf("FAIL wrote %d characters, expected to stop at %d\n", g_lcdWrites, n); fails++; }
  } else if (!strcmp(mode, "flag_on_probe")) {
    if (g_lcdWrites != 0 || g_lcdAddr != 0) { printf("FAIL LCD used after a stalled probe\n"); fails++; }
  } else {
    if (want && g_lcdAddr != want) { printf("FAIL addr %d expected %d\n", g_lcdAddr, want); fails++; }
    if (want && g_lcdWrites == 0) { printf("FAIL nothing written\n"); fails++; }
    if (!want && g_lcdWrites != 0) { printf("FAIL wrote without LCD\n"); fails++; }
  }
  // what the console reports: the address in use, and whether the bus stalled
  bool stalled = !strcmp(mode, "flag_after_writes") || !strcmp(mode, "flag_on_probe");
  if (face::lcdTimedOut() != stalled) { printf("FAIL lcdTimedOut %d\n", face::lcdTimedOut()); fails++; }
  if (!stalled && face::lcdAddress() != want) { printf("FAIL lcdAddress %d expected %d\n", face::lcdAddress(), want); fails++; }
  if (!strcmp(mode, "flag_on_probe") && face::lcdAddress() != 0) { printf("FAIL lcdAddress after stalled probe\n"); fails++; }
  // no scan result when the backpack answered or the bus stalled; none to report when nothing is there
  if (face::strayAddress() != 0) { printf("FAIL strayAddress %d\n", face::strayAddress()); fails++; }
  printf("face %d %s: %s\n", want, mode, fails ? "FAILED" : "ok");
  return fails;
}
