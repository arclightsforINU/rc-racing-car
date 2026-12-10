// Production-car behaviour on the car's outputs, through accessories::update and the real face.cpp:
// ignition on and off (melody, lamp check, READY, headlamp escort), the emergency stop signal,
// the horn and its buzzer priority, and the lock blink on sign-out. One scenario per process (the
// modules keep file-level state): vehicle_test <name>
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
#define REQUIRE(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; return; } } while (0)

static Inputs in;
static DriveState drv;
static std::vector<ToneCall>& log() { return toneLog(); }
static void tick(Cue cue = CUE_NONE) {
  g_millis += 10;
  in.cue = CueEvent();
  in.cue.cue = cue;
  accessories::update(in, drv, g_millis);
  face::refresh();
  in.pressed = 0;
}
static void run(int ms) { for (int i = 0; i < ms / 10; i++) tick(); }
static void press(uint32_t button) { in.pressed = button; tick(); }
static bool is(const ToneCall& c, uint32_t at, unsigned hz, unsigned long ms) {
  return c.atMs == at && c.pin == PIN_BUZZER && c.hz == hz && c.ms == ms;
}
static std::string screen() { return std::string(g_screen[0], 16) + "|" + std::string(g_screen[1], 16); }
static uint8_t left() { return pinLevels()[PIN_TURN_LEFT]; }
static uint8_t right() { return pinLevels()[PIN_TURN_RIGHT]; }
static uint8_t head() { return pinPwm()[PIN_HEADLIGHT]; }
static uint8_t pwm(int pct) { return pct * 255 / 100; }
static bool lampsDark() { return !left() && !right() && head() == 0; }
static const AccessoryState& lamps() { return accessories::state(); }

static void start() {
  g_present.insert(0x27);
  accessories::begin(0);
  face::begin();
  in = Inputs(); in.linkAlive = true;
  drv = DriveState(); drv.gear = GEAR_P; drv.ignitionOn = false;
  g_millis = 1000;
  run(400);                                    // the idle face is fully drawn (one character per tick)
}
// Headlight mode by presses: 0 off, 1 on, 2 auto. Auto is lit when g_analog was low at start().
static void setMode(int presses) { for (int i = 0; i < presses; i++) press(BTN_HEADLIGHT); }
// Ignition on at the next tick; returns the time of that tick. The lamp check, READY and the melody last
// until about 2.5 s later.
static uint32_t ignite() { uint32_t t = g_millis + 10; drv.ignitionOn = true; tick(); return t; }
static uint32_t ignitionOff() { uint32_t t = g_millis + 10; drv.ignitionOn = false; tick(); return t; }
static void drivingSettled(int mode = 0) { start(); setMode(mode); ignite(); run(2500); log().clear(); }

// ---- ignition melodies ----
static void ignition_on_melody() {
  start(); log().clear();
  uint32_t t = ignite(); run(500);
  REQUIRE(log().size() == 4);
  CHECK(is(log()[0], t, 880, 80) && is(log()[1], t + 80, 1109, 80) && is(log()[2], t + 160, 1319, 80) &&
        is(log()[3], t + 240, 1760, 200));
}
static void ignition_off_melody() {
  drivingSettled(); 
  uint32_t t = ignitionOff(); run(500);
  REQUIRE(log().size() == 4);
  CHECK(is(log()[0], t, 1760, 80) && is(log()[1], t + 80, 1319, 80) && is(log()[2], t + 160, 1109, 80) &&
        is(log()[3], t + 240, 880, 220));
}
static void ignition_melody_dropped_when_link_lost() {
  start(); log().clear();
  in.linkAlive = false; run(20); log().clear();
  ignite(); run(300);
  for (const ToneCall& c : log()) CHECK(c.hz == BEEP_LOST_HZ || c.hz == 0);
  in.linkAlive = true; run(1000);
  for (const ToneCall& c : log()) CHECK(c.hz == BEEP_LOST_HZ || c.hz == 0);   // not kept for later
}
// An ignition tune sits with the cue melodies: below the horn, dropped like them.
static void ignition_melody_dropped_under_horn() {
  start(); log().clear();
  in.held |= BTN_HORN; tick(); log().clear();
  ignite(); run(600);
  CHECK(log().empty());
  in.held &= ~BTN_HORN; run(600);
  for (const ToneCall& c : log()) CHECK(c.hz == 0);
}
static void ignition_melody_replaces_cue_melody() {
  start(); log().clear();
  tick(CUE_LOCKED); run(100);                  // one 900 ms note
  size_t n = log().size();
  uint32_t t = ignite();
  run(500);
  REQUIRE(log().size() == n + 5);               // noTone, then the four notes
  CHECK(is(log()[n], t, 0, 0) && is(log()[n + 1], t, 880, 80));
}

// ---- lamp check ----
static int expectedLampCheckHead(int e, int levelPct) {
  int ramp = e < 1000 ? e * 100 / 1000 : e < 1400 ? (1400 - e) * 100 / 400 : 0;
  return max(levelPct, ramp);
}
static void lampCheck(int mode, int levelPct, bool highBeam = false) {
  start(); setMode(mode);
  if (highBeam) in.held |= DPAD_UP;
  ignite();
  for (int e = 0; e <= 2200; e += 10) {
    int want = expectedLampCheckHead(e, levelPct);
    if (head() != pwm(want)) { printf("elapsed %d: head %d expected %d\n", e, head(), pwm(want)); fails++; }
    bool blink = e < 250;
    CHECK(left() == blink && right() == blink);
    tick();
  }
}
static void lamp_check_mode_off() { lampCheck(0, 0); }
static void lamp_check_mode_on() { lampCheck(1, 40); }
static void lamp_check_mode_auto_dark() { g_analog = 0; lampCheck(2, 40); }
static void lamp_check_mode_auto_bright() { g_analog = 1023; lampCheck(2, 0); }
static void lamp_check_high_beam() { lampCheck(0, 100, true); }
// The check is not part of the reported lamp state: telltales follow the real headlights.
static void lamp_check_not_reported() {
  start(); ignite();
  for (int i = 0; i < 150; i++) { CHECK(!lamps().headlights && !lamps().left && !lamps().right); tick(); }
}
static void lamp_check_ends_with_ignition() {
  start(); ignite(); run(300);
  CHECK(head() > 0);
  ignitionOff(); run(10);
  CHECK(lampsDark());
}

// ---- READY on the LCD ----
static void ready_message() {
  start(); in.brake = 50;                      // ignition needs the brake: READY is above the brake face
  ignite(); run(400);
  CHECK(screen() == "     READY      |                ");
  run(1590);                                   // 1990 ms after ignition on
  CHECK(screen() == "     READY      |                ");
  tick(); run(400);                            // READY is over: the brake face is back
  CHECK(screen().find("READY") == std::string::npos && screen().find("(") != std::string::npos);
}
static void ready_reports_a_face_number_below_message() {
  start(); ignite(); run(100);
  CHECK(lamps().face == 6);                    // 7 would make the laptop build the text of the last cue
}
static void ready_replaced_by_sign_in_message() {
  start(); ignite(); run(500);
  tick(CUE_WELCOME); run(400);
  CHECK(screen() == "    WELCOME     |                " && lamps().face == 7);
  run(3000);
  CHECK(screen().find("WELCOME") == std::string::npos);
}
static void ready_not_without_ignition() {
  start(); run(3000);
  CHECK(screen().find("READY") == std::string::npos);
}

// ---- headlights need the ignition ----
static void headlights_need_ignition() {
  start(); setMode(1); run(200);
  CHECK(head() == 0 && !lamps().headlights && lamps().lightMode == 1);
  in.held |= DPAD_UP; run(100);
  CHECK(head() == 0 && !lamps().highBeam);
}
static void brake_light_with_the_emergency_brake() {
  drivingSettled(); run(100); CHECK(!lamps().brakeLight);
  drv.emergencyBrake = true; run(20); CHECK(lamps().brakeLight);
  drv.emergencyBrake = false; run(20); CHECK(!lamps().brakeLight);
}
static void high_beam_with_ignition() {
  drivingSettled();
  in.held |= DPAD_UP; run(50);
  CHECK(head() == pwm(100) && lamps().highBeam && lamps().headlights);
}

// ---- headlamp escort ----
static int expectedEscort(int e) { return e < 12000 ? 40 : e < 13500 ? (13500 - e) * 40 / 1500 : 0; }
static void escortFollows(int from, int to) {
  for (int e = from; e <= to; e += 10) {
    int want = expectedEscort(e);
    if (head() != pwm(want)) { printf("elapsed %d: head %d expected %d\n", e, head(), pwm(want)); fails++; }
    if (lamps().headlights != (want > 0)) { printf("elapsed %d: headlight bit %d\n", e, lamps().headlights); fails++; }
    tick();
  }
}
static void escort_expiry() {
  drivingSettled(1);
  ignitionOff();
  escortFollows(0, 14000);
}
static void escort_after_auto_dark() {
  g_analog = 0; drivingSettled(2);
  CHECK(lamps().headlights);
  ignitionOff();
  escortFollows(0, 14000);
}
static void escort_after_high_beam() {
  drivingSettled(0);
  in.held |= DPAD_UP; run(50);
  ignitionOff();
  in.held &= ~DPAD_UP;
  escortFollows(0, 12000);                 // low beam, not high
}
static void escort_not_when_dark() {
  drivingSettled(0);
  ignitionOff(); run(1000);
  CHECK(head() == 0 && !lamps().headlights);
}
static void escort_ends_on_ignition() {
  g_analog = 0; drivingSettled(2);
  ignitionOff(); run(500);
  CHECK(head() == pwm(40));
  g_analog = 1023; run(1500);                  // daylight: auto would be off; only the escort holds the lamps
  CHECK(head() == pwm(40));
  ignite(); run(2500);
  CHECK(head() == 0 && !lamps().headlights);
}
static void escort_ends_on_headlight_button() {
  drivingSettled(1);
  ignitionOff(); run(3000);
  CHECK(head() == pwm(40));
  press(BTN_HEADLIGHT);
  CHECK(head() == 0 && !lamps().headlights);
  run(2000);
  CHECK(head() == 0);
}
// The escort starts from the last ignition off, not an earlier one.
static void escort_restarts_with_next_ignition_off() {
  drivingSettled(1);
  ignitionOff(); run(5000);
  ignite(); run(2500);
  ignitionOff();
  escortFollows(0, 14000);
}

// ---- emergency stop signal ----
static void essStart() { drivingSettled(); in.brake = 80; drv.moving = true; run(200); }
static void ess_engages_when_stopped() {
  essStart();
  CHECK(!lamps().hazard);                      // still moving
  drv.moving = false; tick();
  CHECK(lamps().hazard);
  run(1000);
  CHECK(lamps().hazard);                       // stays on with the brake released too
  in.brake = 0; run(1000);
  CHECK(lamps().hazard);
}
static void ess_threshold_is_the_flash_threshold() {
  drivingSettled(); in.brake = BRAKE_FLASH_ABOVE_PCT; drv.moving = true; run(100);
  drv.moving = false; run(100);
  CHECK(!lamps().hazard);
  drv.moving = true; in.brake = BRAKE_FLASH_ABOVE_PCT + 1; run(100);
  drv.moving = false; tick();
  CHECK(lamps().hazard);
}
static void ess_not_for_a_brake_from_rest() {
  drivingSettled(); in.brake = 100; run(500);  // never moving
  CHECK(!lamps().hazard);
}
static void ess_needs_the_brake_held_until_the_stop() {
  essStart();
  in.brake = 0; run(100);
  drv.moving = false; run(300);
  CHECK(!lamps().hazard);
  in.brake = 100; run(300);                    // a new hard brake while already stopped
  CHECK(!lamps().hazard);
}
static void ess_not_when_hazards_already_on() {
  drivingSettled(); press(BTN_HAZARD);
  CHECK(lamps().hazard);
  in.brake = 80; drv.moving = true; run(200);
  drv.moving = false; run(200);
  press(BTN_HAZARD);                           // off: nothing else is holding them on
  CHECK(!lamps().hazard);
  run(1000);
  CHECK(!lamps().hazard);
}
// The run-time stop also holds the hazards on: the signal does not engage, so it is not there when that ends.
static void ess_not_when_hazards_on_for_another_reason() {
  drivingSettled(); drv.timeStop = true; run(50);
  CHECK(lamps().hazard);
  in.brake = 80; drv.moving = true; run(200);
  drv.moving = false; run(200);
  drv.timeStop = false; run(100);
  CHECK(!lamps().hazard);
}
static void ess_ends_on_accelerating() {
  essStart(); drv.moving = false; run(300);
  CHECK(lamps().hazard);
  in.brake = 0; in.accel = ESS_RELEASE_ACCEL_PCT - 1; run(300);
  CHECK(lamps().hazard);
  in.accel = ESS_RELEASE_ACCEL_PCT; tick();
  CHECK(!lamps().hazard);
  in.accel = 0; run(500);
  CHECK(!lamps().hazard);
}
static void ess_ends_on_hazard_button() {
  essStart(); drv.moving = false; run(300);
  CHECK(lamps().hazard);
  press(BTN_HAZARD);
  CHECK(!lamps().hazard);
  run(1000);
  CHECK(!lamps().hazard);                      // the press turned it off, not on again
  press(BTN_HAZARD);
  CHECK(lamps().hazard);                       // the next press is the driver's own hazard switch
}
static void ess_again_after_moving() {
  essStart(); drv.moving = false; run(100);
  in.brake = 0; in.accel = 50; run(100);
  CHECK(!lamps().hazard);
  in.accel = 0; drv.moving = true; run(100);
  in.brake = 90; run(100);
  drv.moving = false; tick();
  CHECK(lamps().hazard);
}
static void ess_blinks_the_turn_lamps() {
  essStart(); drv.moving = false; run(20);
  bool seenOn = false, seenOff = false;
  for (int i = 0; i < 80; i++) { (left() && right() ? seenOn : seenOff) = true; tick(); }
  CHECK(seenOn && seenOff);
}

// ---- horn ----
static void horn_steady_while_held() {
  start(); log().clear();
  in.held |= BTN_HORN; tick();
  uint32_t t = g_millis;
  run(2000);
  REQUIRE(log().size() == 1);
  CHECK(is(log()[0], t, HORN_HZ, 0));
  in.held &= ~BTN_HORN; tick();
  REQUIRE(log().size() == 2);
  CHECK(is(log()[1], g_millis, 0, 0));
  run(500);
  CHECK(log().size() == 2);
}
static void horn_wins_over_reverse_beep() {
  start(); drv.gear = GEAR_R; run(1500); log().clear();
  in.held |= BTN_HORN; run(2500);
  size_t n = log().size();
  REQUIRE(n >= 1);
  CHECK(log()[0].hz == HORN_HZ || log()[0].hz == 0);     // a reverse beep may be cut, none follows
  for (const ToneCall& c : log()) CHECK(c.hz != BEEP_REVERSE_HZ);
  log().clear();
  in.held &= ~BTN_HORN; tick();
  REQUIRE(!log().empty());
  CHECK(log()[0].hz == 0 && log()[0].ms == 0);           // noTone ends the horn (a reverse beep may follow at once)
  log().clear(); run(1200);
  bool beeped = false;
  for (const ToneCall& c : log()) beeped = beeped || c.hz == BEEP_REVERSE_HZ;
  CHECK(beeped);                                         // the reverse beep is back
}
static void link_lost_wins_over_horn() {
  start(); in.held |= BTN_HORN; run(300); log().clear();
  in.linkAlive = false; run(1500);
  REQUIRE(!log().empty());
  CHECK(log()[0].hz == 0 && log()[0].ms == 0);           // the horn tone is stopped first
  for (size_t i = 1; i < log().size(); i++) CHECK(log()[i].hz == BEEP_LOST_HZ);
  log().clear();
  in.linkAlive = true; in.held |= BTN_HORN; run(100);    // the horn is back at once
  CHECK(!log().empty() && log().back().hz == HORN_HZ);
}
static void link_lost_beeps_even_with_a_horn_bit() {
  start(); log().clear();
  in.linkAlive = false; in.held |= BTN_HORN; run(1000);
  REQUIRE(!log().empty());
  for (const ToneCall& c : log()) CHECK(c.hz == BEEP_LOST_HZ);
}
static void horn_cuts_a_melody() {
  start(); log().clear();
  tick(CUE_LOCKED); run(100);
  log().clear();
  uint32_t t = g_millis + 10;
  in.held |= BTN_HORN; tick();
  REQUIRE(log().size() == 2);
  CHECK(is(log()[0], t, 0, 0) && is(log()[1], t, HORN_HZ, 0));   // melody stopped, then the horn
  in.held &= ~BTN_HORN; run(2000);
  CHECK(log().size() == 3);                                       // only the final noTone: the melody does not come back
}
static void melody_on_the_tick_the_horn_ends() {
  start(); in.held |= BTN_HORN; run(100); log().clear();
  uint32_t t = g_millis + 10;
  in.held &= ~BTN_HORN; tick(CUE_WELCOME);
  REQUIRE(log().size() == 2);
  CHECK(is(log()[0], t, 0, 0) && is(log()[1], t, 1319, 90));     // the new note is not cut by the horn's noTone
}
static void horn_with_ignition_off_and_in_gear() {
  start(); drv.gear = GEAR_3; log().clear();
  in.held |= BTN_HORN; run(100);
  REQUIRE(log().size() == 1);
  CHECK(log()[0].hz == HORN_HZ);
}

// ---- lock blink on sign-out ----
static void goodbye_blinks_once_when_parked() {
  start();
  tick(CUE_GOODBYE);
  for (int e = 0; e <= 1500; e += 10) {
    bool want = e < 250;
    if (left() != want || right() != want) { printf("elapsed %d: lamps %d %d\n", e, left(), right()); fails++; }
    CHECK(head() == 0);
    tick();
  }
}
static void goodbye_blinks_with_ignition_on() {
  drivingSettled();
  tick(CUE_GOODBYE);
  CHECK(left() == 1 && right() == 1);
  run(300);
  CHECK(left() == 0 && right() == 0);
}
static void goodbye_not_in_gear() {
  start(); drv.gear = GEAR_1;
  tick(CUE_GOODBYE);
  for (int i = 0; i < 100; i++) { CHECK(lampsDark()); tick(); }
}
static void goodbye_ends_when_leaving_p() {
  start();
  tick(CUE_GOODBYE); run(100);
  CHECK(left() == 1);
  drv.gear = GEAR_1; tick();
  CHECK(lampsDark());
}

int main(int argc, char** argv) {
  struct Scenario { const char* name; void (*run)(); };
  static const Scenario SCENARIOS[] = {
      {"ignition_on_melody", ignition_on_melody}, {"ignition_off_melody", ignition_off_melody},
      {"ignition_melody_dropped_when_link_lost", ignition_melody_dropped_when_link_lost},
      {"ignition_melody_dropped_under_horn", ignition_melody_dropped_under_horn},
      {"ignition_melody_replaces_cue_melody", ignition_melody_replaces_cue_melody},
      {"lamp_check_mode_off", lamp_check_mode_off}, {"lamp_check_mode_on", lamp_check_mode_on},
      {"lamp_check_mode_auto_dark", lamp_check_mode_auto_dark}, {"lamp_check_mode_auto_bright", lamp_check_mode_auto_bright},
      {"lamp_check_high_beam", lamp_check_high_beam}, {"lamp_check_not_reported", lamp_check_not_reported},
      {"lamp_check_ends_with_ignition", lamp_check_ends_with_ignition},
      {"ready_message", ready_message}, {"ready_reports_a_face_number_below_message", ready_reports_a_face_number_below_message},
      {"ready_replaced_by_sign_in_message", ready_replaced_by_sign_in_message}, {"ready_not_without_ignition", ready_not_without_ignition},
      {"headlights_need_ignition", headlights_need_ignition}, {"high_beam_with_ignition", high_beam_with_ignition},
      {"escort_expiry", escort_expiry}, {"escort_after_auto_dark", escort_after_auto_dark},
      {"escort_after_high_beam", escort_after_high_beam}, {"escort_not_when_dark", escort_not_when_dark},
      {"escort_ends_on_ignition", escort_ends_on_ignition}, {"escort_ends_on_headlight_button", escort_ends_on_headlight_button},
      {"escort_restarts_with_next_ignition_off", escort_restarts_with_next_ignition_off},
      {"ess_engages_when_stopped", ess_engages_when_stopped},
      {"ess_threshold_is_the_flash_threshold", ess_threshold_is_the_flash_threshold},
      {"ess_not_for_a_brake_from_rest", ess_not_for_a_brake_from_rest},
      {"ess_needs_the_brake_held_until_the_stop", ess_needs_the_brake_held_until_the_stop},
      {"ess_not_when_hazards_already_on", ess_not_when_hazards_already_on},
      {"ess_not_when_hazards_on_for_another_reason", ess_not_when_hazards_on_for_another_reason},
      {"ess_ends_on_accelerating", ess_ends_on_accelerating}, {"ess_ends_on_hazard_button", ess_ends_on_hazard_button},
      {"ess_again_after_moving", ess_again_after_moving}, {"ess_blinks_the_turn_lamps", ess_blinks_the_turn_lamps},
      {"horn_steady_while_held", horn_steady_while_held}, {"horn_wins_over_reverse_beep", horn_wins_over_reverse_beep},
      {"link_lost_wins_over_horn", link_lost_wins_over_horn},
      {"link_lost_beeps_even_with_a_horn_bit", link_lost_beeps_even_with_a_horn_bit},
      {"horn_cuts_a_melody", horn_cuts_a_melody}, {"melody_on_the_tick_the_horn_ends", melody_on_the_tick_the_horn_ends},
      {"horn_with_ignition_off_and_in_gear", horn_with_ignition_off_and_in_gear},
      {"goodbye_blinks_once_when_parked", goodbye_blinks_once_when_parked},
      {"goodbye_blinks_with_ignition_on", goodbye_blinks_with_ignition_on}, {"goodbye_not_in_gear", goodbye_not_in_gear},
      {"goodbye_ends_when_leaving_p", goodbye_ends_when_leaving_p},
      {"brake_light_with_the_emergency_brake", brake_light_with_the_emergency_brake},
  };
  for (const Scenario& s : SCENARIOS) {
    if (strcmp(s.name, argv[1]) != 0) continue;
    s.run();
    printf("vehicle %s: %s\n", s.name, fails ? "FAILED" : "ok");
    return fails;
  }
  printf("vehicle %s: FAILED (unknown scenario)\n", argv[1]);
  return 1;
}
