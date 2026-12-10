// One scenario per process (drive.cpp keeps file-level state): ./rt <name>
// The limit_* scenarios check which cap drive::state().limit reports. The front_* scenarios need a build
// with HAS_FRONT_SONAR true (run.sh builds one), except front_not_fitted, which needs the stage 1 settings.
#include "Arduino.h"
#include "drive.h"
#include "Servo.h"
#include "settings.h"
#include "wheel_link.h"
#include <stdio.h>
#include <string.h>
extern uint16_t g_rear, g_front;
extern bool g_frontNoEcho;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s (out=%d gear=%d)\n", __LINE__, #c, drive::state().output, drive::state().gear); fails++; } } while (0)
static uint32_t now = 0;
static int minOut = 0, maxOut = 0;
static void step(Inputs in, int ticks = 1) {
  for (int i = 0; i < ticks; i++) { now += 10; drive::update(in, now); in.pressed = 0;
    int o = drive::state().output; if (o < minOut) minOut = o; if (o > maxOut) maxOut = o; }
}
static Inputs mk(int accel, int brake, uint32_t pressed = 0) { Inputs in; in.linkAlive = true; in.accel = accel; in.brake = brake; in.pressed = pressed; return in; }
static void resetRange() { minOut = maxOut = 0; }
static Inputs withTest(Inputs in, TestPart part, int level) { in.test.active = true; in.test.part = part; in.test.level = level; return in; }
static int escUs() { return servoUs()[PIN_ESC]; }
static int steerUs() { return servoUs()[PIN_STEER]; }
// ignition on, gear 1, ready to drive
static void startInFirst() {
  drive::begin(0);
  step(mk(0,0), 400);
  step(mk(0,50,BTN_IGNITION));
  step(mk(0,50), 200);
  step(mk(0,50,BTN_PADDLE_UP));
  step(mk(0,0), 10);
  CHECK(drive::state().gear == GEAR_1);
}
static void forwardRun() { step(mk(100,0), 40); CHECK(drive::state().output == 50); }
static void brakeAndRelease() { step(mk(0,60), 5); CHECK(drive::state().output == -60); step(mk(0,0), 5); CHECK(drive::state().output == 0); }

int main(int argc, char** argv) {
  const char* n = argv[1];
  if (!strcmp(n, "brake_after_touch")) {          // item 1
    startInFirst(); forwardRun(); brakeAndRelease();
    step(mk(4,0), 1);                             // 4 % pedal -> 2 % output in first: inside the ESC neutral band
    step(mk(0,0), 1);
    step(mk(0,60), 3);
    CHECK(drive::state().output == 0);            // must be neutral, never a negative (reverse) pulse
  } else if (!strcmp(n, "brake_after_real_run")) { // item 1: a genuine forward run re-arms the brake
    startInFirst(); forwardRun(); brakeAndRelease();
    step(mk(100,0), 40); CHECK(drive::state().output == 50);
    step(mk(0,60), 3); CHECK(drive::state().output == -60);
  } else if (!strcmp(n, "short_blip_not_forward")) { // item 1: one tick above the band is not "ran forward"
    startInFirst(); forwardRun(); brakeAndRelease();
    step(mk(100,0), 3);                           // reaches 9 % for one tick at most
    step(mk(0,0), 3);
    step(mk(0,60), 3);
    CHECK(drive::state().output == 0);
  } else if (!strcmp(n, "reverse_after_brake")) {  // item 2: ESC already braked -> no -30 kick
    startInFirst(); forwardRun(); brakeAndRelease();
    step(mk(0,0), 200);
    step(mk(0,50,BTN_PADDLE_DOWN)); step(mk(0,50,BTN_PADDLE_DOWN));
    CHECK(drive::state().gear == GEAR_R);
    step(mk(0,0), 3);
    resetRange(); step(mk(100,0), 1);
    CHECK(drive::state().output == -3);
    step(mk(100,0), 40);
    CHECK(minOut == -60);
  } else if (!strcmp(n, "reverse_after_coast")) {  // item 2: ESC last ran forward -> brake pulse, neutral, reverse
    startInFirst(); forwardRun(); step(mk(0,0), 300);
    step(mk(0,50,BTN_PADDLE_DOWN)); step(mk(0,50,BTN_PADDLE_DOWN));
    CHECK(drive::state().gear == GEAR_R);
    step(mk(0,0), 3);
    step(mk(100,0), 1); CHECK(drive::state().output == -30);   // brake pulse
    step(mk(100,0), 12); CHECK(drive::state().output == 0);
    step(mk(100,0), 40); CHECK(drive::state().output == -60);
  } else if (!strcmp(n, "reverse_tap")) {          // item 2: tap inside the entry pulse, then press again
    startInFirst(); forwardRun(); step(mk(0,0), 300);
    step(mk(0,50,BTN_PADDLE_DOWN)); step(mk(0,50,BTN_PADDLE_DOWN));
    step(mk(0,0), 3);
    step(mk(100,0), 5);                            // the ESC has seen the brake pulse (>= 40 ms)
    step(mk(0,0), 3);
    step(mk(100,0), 1);
    CHECK(drive::state().output == -3);            // ramped reverse, no second -30 pulse
  } else if (!strcmp(n, "light_brake_unseen")) {     // (a) 5 % brake for 100 ms, then neutral, then full brake
    startInFirst(); forwardRun(); step(mk(0,0), 3);
    step(mk(0,5), 10); CHECK(drive::state().output == -5);
    step(mk(0,0), 5);
    step(mk(0,100), 3);
    CHECK(drive::state().output == 0);              // the ESC saw a brake: next negative would be reverse
  } else if (!strcmp(n, "brake_tick")) {            // (b) single 10 ms brake tick, then full brake
    startInFirst(); forwardRun(); step(mk(0,0), 3);
    step(mk(0,60), 1); step(mk(0,0), 5);
    step(mk(0,100), 3);
    CHECK(drive::state().output == 0);
  } else if (!strcmp(n, "forward_not_sure")) {      // (c) 10 % forward for 1 s, then brake
    startInFirst();
    step(mk(20,0), 100); CHECK(drive::state().output == 10);
    step(mk(0,0), 3);
    step(mk(0,60), 3);
    CHECK(drive::state().output == 0);
  } else if (!strcmp(n, "shift_to_p_under_brake")) { // item 3
    startInFirst(); forwardRun();
    step(mk(0,60), 200);                           // brake held 2 s, stopped
    step(mk(0,60,BTN_PADDLE_DOWN));
    CHECK(drive::state().gear == GEAR_P);
  } else if (!strcmp(n, "no_shift_to_p_without_brake")) {
    startInFirst(); forwardRun();
    step(mk(0,0), 200);
    step(mk(0,0,BTN_PADDLE_DOWN));
    CHECK(drive::state().gear == GEAR_1);
  } else if (!strcmp(n, "limit_link_lost")) {
    drive::begin(0);
    step(mk(0,0), 400);
    Inputs down = mk(0,0); down.linkAlive = false;
    step(down); CHECK(drive::state().limit == LIMIT_LINK_LOST);
  } else if (!strcmp(n, "limit_arming")) {
    drive::begin(0);
    step(mk(0,0), 100); CHECK(drive::state().limit == LIMIT_ARMING);
    step(mk(0,0), 250); CHECK(drive::state().limit == LIMIT_IGNITION_OFF);
  } else if (!strcmp(n, "limit_ignition_off")) {
    drive::begin(0);
    step(mk(0,0), 400); CHECK(drive::state().limit == LIMIT_IGNITION_OFF);
  } else if (!strcmp(n, "limit_park")) {
    drive::begin(0);
    step(mk(0,0), 400);
    step(mk(0,50,BTN_IGNITION)); CHECK(drive::state().ignitionOn);
    step(mk(0,0), 5); CHECK(drive::state().limit == LIMIT_PARK);
  } else if (!strcmp(n, "limit_gear")) {
    startInFirst(); step(mk(0,0), 5); CHECK(drive::state().limit == LIMIT_GEAR);
  } else if (!strcmp(n, "limit_pot")) {
    startInFirst(); g_analog = 0; step(mk(0,0), 200); CHECK(drive::state().limit == LIMIT_POT);
    g_analog = 1023; step(mk(0,0), 200); CHECK(drive::state().limit == LIMIT_GEAR);
  } else if (!strcmp(n, "limit_rear_stop")) {
    startInFirst(); step(mk(0,0), 200);
    step(mk(0,50,BTN_PADDLE_DOWN)); step(mk(0,50,BTN_PADDLE_DOWN));
    CHECK(drive::state().gear == GEAR_R);
    step(mk(0,0), 3); CHECK(drive::state().limit == LIMIT_GEAR);
    g_rear = 15; step(mk(0,0), 1); CHECK(drive::state().limit == LIMIT_REAR_STOP);
    g_rear = 16; step(mk(0,0), 1); CHECK(drive::state().limit == LIMIT_GEAR);
  } else if (!strcmp(n, "limit_time_stop")) {
    startInFirst(); step(mk(0,0), 100*60*10); CHECK(drive::state().limit == LIMIT_TIME_STOP);
  } else if (!strcmp(n, "limit_throttle_held")) {
    // The ignition comes on with the pedal down: P reports PARK first, and in
    // gear 1 the cap stays on the held pedal until it is released once.
    drive::begin(0);
    step(mk(0,0), 400);
    step(mk(30,50,BTN_IGNITION)); CHECK(drive::state().ignitionOn);
    step(mk(30,50), 200); CHECK(drive::state().limit == LIMIT_PARK);
    step(mk(30,50,BTN_PADDLE_UP)); CHECK(drive::state().gear == GEAR_1);
    step(mk(30,0), 5); CHECK(drive::state().limit == LIMIT_THROTTLE_HELD && drive::state().output == 0);
    step(mk(0,0)); CHECK(drive::state().limit == LIMIT_GEAR);
  // circuit check: the commanded part only; ignition off and gear P are the circuit check's rule, not drive's
  } else if (!strcmp(n, "test_esc_forward_clamped")) {
    drive::begin(0); step(mk(0,0), 400);
    resetRange(); step(withTest(mk(0,0), TEST_ESC, 100), 100);
    CHECK(drive::state().output == TEST_ESC_MAX_PCT && minOut >= 0 && maxOut == TEST_ESC_MAX_PCT);   // ramped up, clamped
    CHECK(escUs() == 1500 + TEST_ESC_MAX_PCT * 5);
    step(withTest(mk(0,0), TEST_ESC, 7), 30); CHECK(drive::state().output == 7);
    step(withTest(mk(0,0), TEST_ESC, 0), 3); CHECK(drive::state().output == 0 && escUs() == 1500);
    CHECK(!drive::state().ignitionOn && drive::state().gear == GEAR_P);
  } else if (!strcmp(n, "test_esc_ramps")) {
    drive::begin(0); step(mk(0,0), 400);
    step(withTest(mk(0,0), TEST_ESC, 100), 1); CHECK(drive::state().output == THROTTLE_RAMP_STEP);
  } else if (!strcmp(n, "test_esc_waits_for_arming")) {
    drive::begin(0); step(withTest(mk(0,0), TEST_ESC, 100), 100);   // 1 s after boot
    CHECK(drive::state().output == 0 && escUs() == 1500);
    step(withTest(mk(0,0), TEST_ESC, 100), 150);                    // 2.5 s
    CHECK(drive::state().output == 0);
    step(withTest(mk(0,0), TEST_ESC, 100), 60);                     // past BOOT_NEUTRAL_MS
    CHECK(drive::state().output > 0);
  } else if (!strcmp(n, "test_esc_needs_link")) {
    drive::begin(0); step(mk(0,0), 400);
    Inputs in = withTest(mk(0,0), TEST_ESC, 100); in.linkAlive = false;
    step(in, 50); CHECK(drive::state().output == 0);
  } else if (!strcmp(n, "test_other_parts_leave_the_esc_neutral")) {
    drive::begin(0); step(mk(0,0), 400);
    for (int part = TEST_NONE; part < TEST_PART_COUNT; part++) {
      if (part == TEST_ESC) continue;
      step(withTest(mk(0,0), (TestPart)part, 100), 30);
      CHECK(drive::state().output == 0 && escUs() == 1500);
    }
  } else if (!strcmp(n, "test_ending_cuts_the_esc")) {
    drive::begin(0); step(mk(0,0), 400);
    step(withTest(mk(0,0), TEST_ESC, 100), 40); CHECK(drive::state().output == TEST_ESC_MAX_PCT);
    step(mk(0,0), 1); CHECK(drive::state().output == 0 && escUs() == 1500);
  } else if (!strcmp(n, "test_steer")) {
    drive::begin(0); step(mk(0,0), 400);
    const int center = STEER_CENTER_US, range = STEER_RANGE_US;
    step(withTest(mk(0,0), TEST_STEER, 0), 1);   CHECK(steerUs() == center + (STEER_REVERSE ? range : -range));
    step(withTest(mk(0,0), TEST_STEER, 50), 1);  CHECK(steerUs() == center);
    step(withTest(mk(0,0), TEST_STEER, 100), 1); CHECK(steerUs() == center + (STEER_REVERSE ? -range : range));
    step(withTest(mk(0,0), TEST_STEER, 25), 1);  CHECK(steerUs() == center + (STEER_REVERSE ? range : -range) / 2);
    Inputs wheel = mk(0,0); wheel.steer = 80;   // the wheel is ignored in test mode, except when steering is the part
    step(withTest(wheel, TEST_HEADLIGHT, 100), 1); CHECK(steerUs() == center);
    step(wheel, 1); CHECK(steerUs() == center + (STEER_REVERSE ? -1 : 1) * 80 * range / 100);   // and followed again afterwards
  // front sonar (stage 2)
  } else if (!strcmp(n, "front_cap_follows_the_distance")) {
    startInFirst();
    g_front = 300; step(mk(100,0), 40); CHECK(drive::state().output == 50 && drive::state().limit == LIMIT_GEAR);
    g_front = 160; step(mk(100,0), 1);  CHECK(drive::state().output == 40 && drive::state().limit == LIMIT_FRONT_OBSTACLE);
    g_front = 101; step(mk(100,0), 1);  CHECK(drive::state().output == 0);
    g_front = 250; step(mk(100,0), 40); CHECK(drive::state().output == 50 && drive::state().limit == LIMIT_GEAR);
    g_front = 65535; step(mk(100,0), 1); CHECK(drive::state().output == 50);   // nothing in range
    CHECK(!drive::state().emergencyBrake);
  } else if (!strcmp(n, "front_brake_once_when_closing_in")) {
    startInFirst(); forwardRun();
    g_front = 150; step(mk(100,0), 1);
    g_front = 95;  step(mk(100,0), 1);
    CHECK(drive::state().output == -FRONT_BRAKE_PCT && drive::state().emergencyBrake);
    step(mk(100,0), FRONT_BRAKE_MS / 10 - 2); CHECK(drive::state().output == -FRONT_BRAKE_PCT);
    step(mk(100,0), 2); CHECK(drive::state().output == 0 && drive::state().emergencyBrake);
    g_front = 80; step(mk(100,0), 50);   // still closing: no second pulse, the cap holds neutral
    CHECK(drive::state().output == 0 && minOut >= -FRONT_BRAKE_PCT && drive::state().emergencyBrake);
    resetRange(); g_front = 101; step(mk(0,0), 1); CHECK(!drive::state().emergencyBrake);
    g_front = 95; step(mk(0,0), 1); CHECK(drive::state().output == 0);   // after the brake the ESC would take it as reverse
  } else if (!strcmp(n, "front_no_brake_without_a_forward_run")) {
    startInFirst();
    g_front = 150; step(mk(0,0), 1); g_front = 95; step(mk(0,0), 1);
    CHECK(drive::state().output == 0 && minOut == 0 && !drive::state().emergencyBrake);
  } else if (!strcmp(n, "front_no_brake_when_not_closing_in")) {
    startInFirst(); forwardRun();
    g_front = 95; step(mk(100,0), 5);    // first reading inside: nothing to compare with
    g_front = 94; step(mk(100,0), 5);    // within the sonar's jitter
    CHECK(drive::state().output == 0 && minOut == 0 && !drive::state().emergencyBrake);
    g_front = 91; step(mk(100,0), 1);
    CHECK(drive::state().output == -FRONT_BRAKE_PCT && drive::state().emergencyBrake);
  } else if (!strcmp(n, "front_fault_caps_at_first_gear")) {
    startInFirst(); step(mk(0,0,BTN_PADDLE_UP)); step(mk(0,0,BTN_PADDLE_UP));
    CHECK(drive::state().gear == GEAR_3);
    step(mk(100,0), 40); CHECK(drive::state().output == 100);
    g_frontNoEcho = true; step(mk(100,0), 1);
    CHECK(drive::state().output == GEAR_SHARE_1_PCT && drive::state().limit == LIMIT_FRONT_FAULT);
    g_frontNoEcho = false; step(mk(100,0), 40); CHECK(drive::state().output == 100);
  } else if (!strcmp(n, "front_ignored_in_reverse")) {
    startInFirst(); step(mk(0,0), 200);
    step(mk(0,50,BTN_PADDLE_DOWN)); step(mk(0,50,BTN_PADDLE_DOWN)); CHECK(drive::state().gear == GEAR_R);
    g_front = 50; g_frontNoEcho = true; step(mk(0,0), 3); step(mk(100,0), 40);
    CHECK(drive::state().output == -GEAR_SHARE_R_PCT && drive::state().limit == LIMIT_GEAR && !drive::state().emergencyBrake);
  } else if (!strcmp(n, "front_not_fitted")) {
    startInFirst(); forwardRun();
    g_front = 150; step(mk(100,0), 1); g_front = 50; g_frontNoEcho = true; step(mk(100,0), 10);
    CHECK(drive::state().output == 50 && drive::state().limit == LIMIT_GEAR && !drive::state().emergencyBrake);
  } else { printf("unknown\n"); return 2; }
  printf("%s: %s\n", n, fails ? "FAILED" : "ok");
  return fails;
}
