// Sign-in cues on the car's outputs, through accessories::update and the real face.cpp:
// melodies and their priority against the car's own beeps, the LCD message, the face
// byte and the welcome lights. One scenario per process (the modules keep file-level
// state): cue_test <name>
#include "Arduino.h"
#include "Wire.h"
#include "LiquidCrystal_I2C.h"
#include "accessories.h"
#include "face.h"
#include "settings.h"
#include "wheel_link.h"
#include <stdio.h>
#include <string.h>
#include <string>
#include <vector>
uint32_t g_micros, g_millis;
int g_analog = 1023;
SerialMock Serial;
std::set<int> g_present; int g_probeLast; TwoWire Wire; int g_lcdAddr = 0, g_lcdWrites = 0, g_flagAfterWrites = 0;
bool g_timeoutFlag = false, g_timeoutOnProbe = false;
char g_screen[2][17];

static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
// Ends the scenario when what follows would read past the end of the log.
#define REQUIRE(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; return; } } while (0)

static Inputs in;
static DriveState drv;
static std::vector<ToneCall>& log() { return toneLog(); }
// One 10 ms loop pass as car.cpp runs it: the cue and button presses last one tick.
static void tick(Cue cue = CUE_NONE, const char* name = "") {
  g_millis += 10;
  in.cue = CueEvent();
  in.cue.cue = cue;
  strncpy(in.cue.name, name, CUE_NAME_CHARS);
  accessories::update(in, drv, g_millis);
  face::refresh();
  in.pressed = 0;
}
static void run(int ms) { for (int i = 0; i < ms / 10; i++) tick(); }
static void tickWith(Cue cue, Gear gear, bool alive = true) { drv.gear = gear; in.linkAlive = alive; tick(cue); }
static void runWith(int ms, Gear gear, bool alive = true) { drv.gear = gear; in.linkAlive = alive; run(ms); }
static void setGear(Gear g) { drv.gear = g; }
static void setLink(bool alive) { in.linkAlive = alive; }
// The calls made at or after `since`.
static std::vector<ToneCall> after(uint32_t since) {
  std::vector<ToneCall> out;
  for (const ToneCall& c : log()) if (c.atMs >= since) out.push_back(c);
  return out;
}
static bool is(const ToneCall& c, uint32_t at, unsigned hz, unsigned long ms) {
  return c.atMs == at && c.pin == PIN_BUZZER && c.hz == hz && c.ms == ms;
}
static bool isNoTone(const ToneCall& c, uint32_t at) { return is(c, at, 0, 0); }
static std::string screen() { return std::string(g_screen[0], 16) + "|" + std::string(g_screen[1], 16); }

static void start() {
  g_present.insert(0x27);
  accessories::begin(0);
  face::begin();
  in = Inputs(); in.linkAlive = true;
  drv = DriveState(); drv.gear = GEAR_P; drv.ignitionOn = false;
  g_millis = 1000;
  run(400);                                    // the idle face is fully drawn (one character per tick)
}

// ---- melodies: every note starts on its scheduled tick, rests make no call ----
static void welcome() {
  start(); log().clear();
  uint32_t t = g_millis + 10;
  tick(CUE_WELCOME); run(500);
  REQUIRE(log().size() == 3);
  CHECK(is(log()[0], t, 1319, 90) && is(log()[1], t + 120, 1568, 90) && is(log()[2], t + 240, 2093, 180));
}
static void denied() {
  start(); log().clear();
  uint32_t t = g_millis + 10;
  tick(CUE_DENIED); run(500);
  REQUIRE(log().size() == 2);
  CHECK(is(log()[0], t, 2300, 120) && is(log()[1], t + 230, 2300, 120));
}
static void locked() {
  start(); log().clear();
  uint32_t t = g_millis + 10;
  tick(CUE_LOCKED); run(1500);
  REQUIRE(log().size() == 1);
  CHECK(is(log()[0], t, 880, 900));
}
static void goodbye() {
  start(); log().clear();
  uint32_t t = g_millis + 10;
  tick(CUE_GOODBYE); run(500);
  REQUIRE(log().size() == 2);
  CHECK(is(log()[0], t, 1568, 120) && is(log()[1], t + 150, 1047, 200));
}
// A late tick delays one note but not the rest of the melody.
static void late_tick() {
  start(); log().clear();
  uint32_t t = g_millis + 10;
  tick(CUE_WELCOME); run(90);
  g_millis += 50;                             // the loop stalled over the second note's start at +120
  run(300);
  REQUIRE(log().size() == 3);
  CHECK(is(log()[0], t, 1319, 90) && is(log()[1], t + 150, 1568, 90) && is(log()[2], t + 240, 2093, 180));
}
static void silent_without_cue() { start(); log().clear(); run(2000); CHECK(log().empty()); }

// ---- priority: the car's own beeps win ----
static void dropped_in_reverse() {
  start(); log().clear();
  tickWith(CUE_WELCOME, GEAR_R); runWith(1000, GEAR_R);
  for (const ToneCall& c : log()) CHECK(c.hz == BEEP_REVERSE_HZ);
  CHECK(!log().empty());
  size_t before = log().size();
  runWith(1000, GEAR_P);                          // leaving R does not bring the dropped cue back
  CHECK(log().size() == before && !log().empty());
  for (const ToneCall& c : log()) CHECK(c.hz != 1319);
}
static void dropped_when_link_lost() {
  start(); log().clear();
  tickWith(CUE_DENIED, GEAR_P, false); runWith(500, GEAR_P, false);
  for (const ToneCall& c : log()) CHECK(c.hz == BEEP_LOST_HZ);
  CHECK(!log().empty());
  runWith(1000, GEAR_P, true);
  for (const ToneCall& c : log()) CHECK(c.hz == BEEP_LOST_HZ);
}
static void cut_by_reverse() {
  start(); log().clear();
  tick(CUE_LOCKED); run(200);                 // locked: one 900 ms note
  uint32_t cutAt = g_millis + 10;
  tickWith(CUE_NONE, GEAR_R);
  std::vector<ToneCall> a = after(cutAt);
  CHECK(!a.empty() && isNoTone(a[0], cutAt));
  runWith(1500, GEAR_R);
  for (const ToneCall& c : after(cutAt)) CHECK(c.hz == 0 || c.hz == BEEP_REVERSE_HZ);
  CHECK(log().size() >= 3);
}
static void cut_by_link_lost() {
  start(); log().clear();
  tick(CUE_WELCOME); run(130);                // second note (1568) has started
  uint32_t cutAt = g_millis + 10;
  tickWith(CUE_NONE, GEAR_P, false);
  std::vector<ToneCall> a = after(cutAt);
  CHECK(!a.empty() && isNoTone(a[0], cutAt));
  runWith(1000, GEAR_P, false);
  for (const ToneCall& c : after(cutAt)) CHECK(c.hz == 0 || c.hz == BEEP_LOST_HZ);
}
static void cut_after_last_note_started() {   // the last note is still sounding, so it is cut too
  start(); log().clear();
  tick(CUE_WELCOME); run(260);                // 2093 Hz started at +240, lasts until +420
  uint32_t cutAt = g_millis + 10;
  tickWith(CUE_NONE, GEAR_R);
  CHECK(!after(cutAt).empty() && isNoTone(after(cutAt)[0], cutAt));
}
static void no_notone_when_silent() {         // nothing playing: nothing to cut
  start(); log().clear();
  tick(CUE_WELCOME); run(500);
  log().clear();
  runWith(100, GEAR_R);
  for (const ToneCall& c : log()) CHECK(c.hz == BEEP_REVERSE_HZ);
}
static void plays_after_beeping_ends() {
  start(); log().clear();
  runWith(300, GEAR_R);
  log().clear();
  tickWith(CUE_GOODBYE, GEAR_P); run(500);
  REQUIRE(log().size() == 2);
  CHECK(log()[0].hz == 1568 && log()[1].hz == 1047);
}

// ---- a new cue replaces a melody in progress ----
static void replaced() {
  start(); log().clear();
  tick(CUE_WELCOME); run(130);                // 1319 and 1568 have started
  uint32_t t = g_millis + 10;
  size_t n = log().size();
  tick(CUE_DENIED); run(500);
  CHECK(n == 2);
  REQUIRE(log().size() == n + 3);               // noTone, then both denied notes
  CHECK(isNoTone(log()[n], t) && is(log()[n + 1], t, 2300, 120) && is(log()[n + 2], t + 230, 2300, 120));
  for (const ToneCall& c : after(t)) CHECK(c.hz != 2093 && c.hz != 1568);
}
static void same_cue_again_restarts() {
  start(); log().clear();
  tick(CUE_WELCOME); run(500);
  log().clear();
  uint32_t t = g_millis + 10;
  tick(CUE_WELCOME); run(500);
  REQUIRE(log().size() == 3);
  CHECK(is(log()[0], t, 1319, 90));
}

static void greet() {
  start(); log().clear();
  uint32_t t = g_millis + 10;
  tick(CUE_GREET); run(500);
  REQUIRE(log().size() == 2);
  CHECK(is(log()[0], t, 1568, 100) && is(log()[1], t + 140, 2093, 220));
}

// ---- LCD message and face byte ----
// Both rows, centred on 16 columns, separated by '|'.
static void message_table() {
  struct Case { Cue cue; const char* name; const char* shown; };
  static const Case CASES[] = {
      {CUE_WELCOME, "Ann",      "    WELCOME     |      Ann       "},
      {CUE_WELCOME, "ABCDEFGH", "    WELCOME     |    ABCDEFGH    "},
      {CUE_GREET,   "Ann",      "     HELLO      |      Ann       "},
      {CUE_DENIED,  "Ann",      " ACCESS DENIED  |      Ann       "},
      {CUE_DENIED,  "",         " ACCESS DENIED  |                "},
      {CUE_LOCKED,  "Ann",      "   PIN LOCKED   |TRY AGAIN LATER "},
      {CUE_GOODBYE, "Ann",      "    GOODBYE     |      Ann       "},
      {CUE_WELCOME, "",         "    WELCOME     |                "},
  };
  start();
  for (const Case& c : CASES) {
    tick(c.cue, c.name);
    run(400);
    if (screen() != c.shown) { printf("cue %d name '%s': got [%s]\n", c.cue, c.name, screen().c_str()); fails++; }
    CHECK(accessories::state().face == 7);
    run(GREETING_MS);                         // expires; the idle face is back
    CHECK(accessories::state().face == 6);
  }
}
static void message_timeout() {
  start();
  uint32_t t = g_millis + 10;
  tick(CUE_WELCOME, "Ann");
  run(2980);                                  // now at t + 2980
  CHECK(g_millis == t + 2980 && accessories::state().face == 7);
  tick();                                     // t + 2990
  CHECK(accessories::state().face == 7);
  tick();                                     // t + 3000 = GREETING_MS after the cue
  CHECK(accessories::state().face == 6);
  run(400);
  CHECK(screen() != "    WELCOME     |      Ann       " && screen().find("WELCOME") == std::string::npos);
}
// One LCD character per loop, as for the faces: the message does not arrive in one burst.
static void message_is_incremental() {
  start();
  int before = g_lcdWrites;
  tick(CUE_WELCOME, "Ann");
  CHECK(g_lcdWrites - before <= (int)LCD_CHARS_PER_LOOP);
  CHECK(screen().find("WELCOME") == std::string::npos);
  for (int i = 0; i < 40; i++) { int w = g_lcdWrites; tick(); CHECK(g_lcdWrites - w <= (int)LCD_CHARS_PER_LOOP); }
  CHECK(screen() == "    WELCOME     |      Ann       ");
}
static void message_replaced() {
  start();
  tick(CUE_WELCOME, "Ann"); run(1000);
  uint32_t t = g_millis + 10;
  tick(CUE_DENIED, "Bob"); run(400);
  CHECK(screen() == " ACCESS DENIED  |      Bob       ");
  run(2400);                                  // 2800 ms after the second cue, 3.8 s after the first
  CHECK(g_millis == t + 2800 + 0 && accessories::state().face == 7);
  run(200);
  CHECK(accessories::state().face == 6);
}
// The message sits above every face except link lost.
static void message_priority() {
  start();
  tick(CUE_WELCOME, "Ann"); run(400);
  in.brake = 100; run(20);
  CHECK(accessories::state().face == 7);      // above braking
  in.brake = 0; drv.gear = GEAR_R; run(20);
  CHECK(accessories::state().face == 7);      // above looking back
  drv.gear = GEAR_P; in.linkAlive = false; run(20);
  CHECK(accessories::state().face == 1);      // link lost wins
  run(400);
  CHECK(screen().find("WELCOME") == std::string::npos);
  in.linkAlive = true; run(400);              // still within 3 s: the message is back
  CHECK(accessories::state().face == 7 && screen() == "    WELCOME     |      Ann       ");
}
static void message_cue_during_link_lost() {
  start();
  in.linkAlive = false; run(100);
  tick(CUE_GOODBYE, "Ann"); run(200);
  CHECK(accessories::state().face == 1);
  in.linkAlive = true; run(400);
  CHECK(accessories::state().face == 7 && screen() == "    GOODBYE     |      Ann       ");
}

// ---- welcome lights ----
static uint8_t left() { return pinLevels()[PIN_TURN_LEFT]; }
static uint8_t right() { return pinLevels()[PIN_TURN_RIGHT]; }
static uint8_t head() { return pinPwm()[PIN_HEADLIGHT]; }
static uint8_t pwm(int pct) { return pct * 255 / 100; }
static bool lampsDark() { return !left() && !right() && head() == 0; }

// Cue at the next tick (elapsed 0); `check` is called after each tick with the elapsed time.
static void lightsFor(Cue cue, void (*check)(int elapsed)) {
  tick(cue, "Ann");
  for (int e = 0; e <= 2200; e += 10) { check(e); tick(); }
}
static void expectSequence(int e) {
  bool blink = e < 1000 && e % 500 < 250;
  CHECK(left() == blink && right() == blink);
  int pct = e < 2000 ? (e < 1000 ? e : 2000 - e) * 60 / 1000 : 0;
  if (head() != pwm(pct)) { printf("elapsed %d: head %d expected %d\n", e, head(), pwm(pct)); fails++; }
}
static void lights_welcome() { start(); lightsFor(CUE_WELCOME, expectSequence); }
static void lights_greet() { start(); lightsFor(CUE_GREET, expectSequence); }
static void lights_not_for_other_cues() {
  start();
  const Cue others[] = {CUE_DENIED, CUE_LOCKED};  // goodbye blinks the turn lamps: vehicle_test.cpp
  for (Cue c : others) {
    tick(c, "Ann");
    for (int i = 0; i < 300; i++) { CHECK(lampsDark()); tick(); }
  }
}
static void lights_after_the_end_stay_dark() {
  start();
  tick(CUE_WELCOME); run(2100);
  for (int i = 0; i < 100; i++) { CHECK(lampsDark()); tick(); }
}
static void lights_restart_on_new_cue() {
  start();
  tick(CUE_WELCOME); run(1500);
  tick(CUE_GREET);                            // elapsed 0 again
  CHECK(head() == 0 && left() == 1);
  run(1000);
  CHECK(head() == pwm(60));
}
// A headlight level in use (here the escort after ignition off) is never lowered by the fade.
static void lights_headlights_on() {
  start();
  drv.ignitionOn = true;
  in.pressed = BTN_HEADLIGHT; tick(); run(2500);   // the lamp check is over
  CHECK(head() == pwm(HEAD_LOW_PCT));
  drv.ignitionOn = false; tick();
  CHECK(head() == pwm(HEAD_LOW_PCT));
  tick(CUE_WELCOME);
  for (int i = 0; i < 220; i++) { CHECK(head() >= pwm(HEAD_LOW_PCT)); tick(); }
  CHECK(head() == pwm(HEAD_LOW_PCT));
}

// How the lamps get busy: a change of the inputs applied before the cue or during the sequence.
enum Busy { IGNITION, GEAR, BRAKE, HAZARD, STEER, LANE, LINK };
static void makeBusy(Busy b) {
  switch (b) {
    case IGNITION: drv.ignitionOn = true; break;
    case GEAR:     drv.gear = GEAR_1; break;
    case BRAKE:    in.brake = 50; break;
    case HAZARD:   in.pressed = BTN_HAZARD; break;
    case STEER:    in.steer = 50; break;
    case LANE:     in.pressed = DPAD_LEFT; break;
    case LINK:     in.linkAlive = false; break;
  }
}
static bool turnLampsBlink(Busy b) { return b == HAZARD || b == STEER || b == LANE || b == LINK; }
static void blocked(Busy b) {
  start();
  makeBusy(b);
  tick(); run(b == IGNITION ? 2500 : 100);    // the busy state is in effect; for the ignition, the lamp check and READY are over
  uint8_t headlight = head();
  tick(CUE_WELCOME);
  for (int i = 0; i < 230; i++) { CHECK(head() == headlight); tick(); }
  if (!turnLampsBlink(b)) CHECK(lampsDark());
}
// Welcome lights running at 500 ms (turn lamps would be on, headlights at 30 %), then the lamps get busy.
static void ended(Busy b) {
  start();
  tick(CUE_WELCOME); run(500);
  CHECK(left() == 1 && head() == pwm(30));
  makeBusy(b);
  tick();
  CHECK(head() == 0);                         // normal lamp logic: headlights off
  if (!turnLampsBlink(b) && b != IGNITION) CHECK(lampsDark());  // the ignition starts the lamp check, which blinks
  // the sequence does not come back when the lamps are free again
  drv = DriveState(); in = Inputs(); in.linkAlive = true; in.pressed = 0;
  if (b == HAZARD) in.pressed = BTN_HAZARD;   // switch hazard off again
  run(3000);
  CHECK(lampsDark());
}
static void blocked_ignition() { blocked(IGNITION); }
static void blocked_gear() { blocked(GEAR); }
static void blocked_brake() { blocked(BRAKE); }
static void blocked_hazard() { blocked(HAZARD); }
static void blocked_steer() { blocked(STEER); }
static void blocked_lane() { blocked(LANE); }
static void blocked_link() { blocked(LINK); }
static void ended_ignition() { ended(IGNITION); }
static void ended_gear() { ended(GEAR); }
static void ended_brake() { ended(BRAKE); }
static void ended_hazard() { ended(HAZARD); }
static void ended_steer() { ended(STEER); }
static void ended_lane() { ended(LANE); }
static void ended_link() { ended(LINK); }

int main(int argc, char** argv) {
  struct Scenario { const char* name; void (*run)(); };
  static const Scenario SCENARIOS[] = {
      {"welcome", welcome}, {"denied", denied}, {"locked", locked}, {"goodbye", goodbye}, {"late_tick", late_tick},
      {"silent_without_cue", silent_without_cue},
      {"dropped_in_reverse", dropped_in_reverse}, {"dropped_when_link_lost", dropped_when_link_lost},
      {"cut_by_reverse", cut_by_reverse}, {"cut_by_link_lost", cut_by_link_lost},
      {"cut_after_last_note_started", cut_after_last_note_started},
      {"no_notone_when_silent", no_notone_when_silent}, {"plays_after_beeping_ends", plays_after_beeping_ends},
      {"replaced", replaced}, {"same_cue_again_restarts", same_cue_again_restarts}, {"greet", greet},
      {"message_table", message_table}, {"message_timeout", message_timeout}, {"message_is_incremental", message_is_incremental},
      {"message_replaced", message_replaced}, {"message_priority", message_priority},
      {"message_cue_during_link_lost", message_cue_during_link_lost},
      {"lights_welcome", lights_welcome}, {"lights_greet", lights_greet}, {"lights_not_for_other_cues", lights_not_for_other_cues},
      {"lights_after_the_end_stay_dark", lights_after_the_end_stay_dark}, {"lights_restart_on_new_cue", lights_restart_on_new_cue},
      {"lights_headlights_on", lights_headlights_on},
      {"blocked_ignition", blocked_ignition}, {"blocked_gear", blocked_gear}, {"blocked_brake", blocked_brake},
      {"blocked_hazard", blocked_hazard}, {"blocked_steer", blocked_steer}, {"blocked_lane", blocked_lane},
      {"blocked_link", blocked_link},
      {"ended_ignition", ended_ignition}, {"ended_gear", ended_gear}, {"ended_brake", ended_brake},
      {"ended_hazard", ended_hazard}, {"ended_steer", ended_steer}, {"ended_lane", ended_lane}, {"ended_link", ended_link},
  };
  for (const Scenario& s : SCENARIOS) {
    if (strcmp(s.name, argv[1]) != 0) continue;
    s.run();
    printf("cue %s: %s\n", s.name, fails ? "FAILED" : "ok");
    return fails;
  }
  printf("cue %s: FAILED (unknown scenario)\n", argv[1]);
  return 1;
}
