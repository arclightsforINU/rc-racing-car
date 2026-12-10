// Circuit check: acceptance and refusal rules (circuit_check.cpp), the sense readings, and what every
// output does while it runs (accessories.cpp with the real face.cpp). One scenario per process (the
// modules keep file-level state): circuit_test <name>
#include "Arduino.h"
#include "Servo.h"
#include "Wire.h"
#include "LiquidCrystal_I2C.h"
#include "accessories.h"
#include "circuit_check.h"
#include "face.h"
#include "settings.h"
#include "sonar.h"
#include "status_frame.h"
#include "wheel_link.h"
#include "wheel_speed.h"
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
static uint16_t g_rearCm = DISTANCE_NONE, g_frontCm = DISTANCE_NONE, g_pulses = 0;
namespace sonar { uint16_t distanceCm(SonarId id) { return id == SONAR_REAR ? g_rearCm : g_frontCm; } }
namespace wheel_speed { uint16_t pulseCount() { return g_pulses; } }

static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
#define REQUIRE(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; return; } } while (0)

static Inputs in;
static DriveState drv;
static TestState command;     // what the link reports: the latest test frame
static std::vector<ToneCall>& log() { return toneLog(); }

// One 10 ms loop pass: the circuit check first, then the outputs, as car.cpp does.
static void tick(Cue cue = CUE_NONE) {
  g_millis += 10;
  in.cue = CueEvent();
  in.cue.cue = cue;
  in.test = circuit_check::update(command, in.linkAlive, drv, g_millis);
  accessories::update(in, drv, g_millis);
  face::refresh();
  in.pressed = 0;
}
static void run(int ms) { for (int i = 0; i < ms / 10; i++) tick(); }
static void test(TestPart part, int level) { command.active = true; command.part = part; command.level = level; }
static void endTest() { command = TestState(); }
static uint8_t left() { return pinLevels()[PIN_TURN_LEFT]; }
static uint8_t right() { return pinLevels()[PIN_TURN_RIGHT]; }
static uint8_t reverse() { return pinLevels()[PIN_REVERSE_LIGHT]; }
static uint8_t head() { return pinPwm()[PIN_HEADLIGHT]; }
static uint8_t tail() { return pinPwm()[PIN_TAIL]; }
static int wiperDeg() { return servoDeg()[PIN_WIPER]; }
static uint8_t pwm(int pct) { return pct * 255 / 100; }
static std::string screen() { return std::string(g_screen[0], 16) + "|" + std::string(g_screen[1], 16); }
static const AccessoryState& lamps() { return accessories::state(); }

static void start() {
  g_present.insert(0x27);
  accessories::begin(0);
  face::begin();
  in = Inputs(); in.linkAlive = true;
  drv = DriveState(); drv.gear = GEAR_P; drv.ignitionOn = false;
  command = TestState();
  g_millis = 1000;
  run(400);
}

// ---- acceptance ----
static void accepted_when_parked_and_linked() {
  start();
  test(TEST_TAIL, 70); tick();
  CHECK(in.test.active && in.test.part == TEST_TAIL && in.test.level == 70);
  CHECK(circuit_check::status() == (0x8000 | TEST_TAIL << 8 | 70) && circuit_check::refusal() == REFUSED_NONE);
  test(TEST_NONE, 0); tick();                       // sensor readout only: still a test
  CHECK(in.test.active && circuit_check::status() == 0x8000);
}
static void refused(bool ignition, Gear gear, bool alive, TestRefusal why) {
  start();
  drv.ignitionOn = ignition; drv.gear = gear; in.linkAlive = alive;
  test(TEST_HEADLIGHT, 100); run(100);
  CHECK(!in.test.active && circuit_check::status() == 0);
  CHECK(circuit_check::refusal() == why);
  CHECK(head() == 0 || ignition);                   // the outputs stay under normal control (ignition off: no headlights)
}
static void refused_ignition() { refused(true, GEAR_P, true, REFUSED_IGNITION); }
static void refused_gear() { refused(false, GEAR_1, true, REFUSED_GEAR); }
static void refused_gear_reverse() { refused(false, GEAR_R, true, REFUSED_GEAR); }
static void refused_link() { refused(false, GEAR_P, false, REFUSED_LINK); }
static void refused_reason_order() {              // ignition before gear before link
  refused(true, GEAR_2, false, REFUSED_IGNITION);
  start();
  drv.gear = GEAR_2; in.linkAlive = false; test(TEST_TAIL, 50); run(30);
  CHECK(circuit_check::refusal() == REFUSED_GEAR);
}
static void refusal_ends_with_the_frames() {
  start();
  drv.gear = GEAR_3; test(TEST_TAIL, 50); run(50);
  CHECK(circuit_check::refusal() == REFUSED_GEAR);
  endTest(); tick();                                // frames stopped (the link's timeout)
  CHECK(circuit_check::refusal() == REFUSED_NONE);
  drv.gear = GEAR_P; test(TEST_TAIL, 50); tick();   // accepted: no refusal
  CHECK(in.test.active && circuit_check::refusal() == REFUSED_NONE);
}
static void ends_when_a_condition_fails() {
  start();
  test(TEST_HEADLIGHT, 100); run(100);
  CHECK(head() == pwm(100) && circuit_check::status() != 0);
  drv.ignitionOn = true; tick();
  CHECK(!in.test.active && circuit_check::status() == 0 && circuit_check::refusal() == REFUSED_IGNITION);
  drv.ignitionOn = false; in.linkAlive = false; tick();
  CHECK(!in.test.active && circuit_check::refusal() == REFUSED_LINK);
  in.linkAlive = true; tick();                      // the frames are still coming: accepted again
  CHECK(in.test.active && circuit_check::refusal() == REFUSED_NONE);
}
static void ends_when_the_frames_stop() {
  start();
  test(TEST_TAIL, 100); run(100);
  CHECK(tail() == pwm(100));
  endTest(); tick();
  CHECK(!in.test.active && circuit_check::status() == 0 && tail() == 0);
}

// ---- sense readings ----
static void sense_readings() {
  start();
  g_analog = 700; pinReading(PIN_LIGHT_SENSOR) = 312; g_rearCm = 42; g_frontCm = DISTANCE_NONE; g_pulses = 65530;
  uint16_t before = circuit_check::senseCount();
  test(TEST_NONE, 0); tick();
  CHECK(circuit_check::senseCount() == before + 1);   // the first reading comes at once
  const TestSense& s = circuit_check::sense();
  CHECK(s.pot == 700 && s.light == 312 && s.rearCm == 42 && s.frontCm == DISTANCE_NONE && s.pulses == 0);
  g_pulses = 4; g_rearCm = DISTANCE_NONE; g_frontCm = 120; pinReading(PIN_LIGHT_SENSOR) = 1000; g_analog = 3;
  for (int i = 0; i < 19; i++) { tick(); CHECK(circuit_check::senseCount() == before + 1); }   // 190 ms later
  tick();                                             // 200 ms
  CHECK(circuit_check::senseCount() == before + 2);
  CHECK(s.pot == 3 && s.light == 1000 && s.rearCm == DISTANCE_NONE && s.frontCm == 120 && s.pulses == 10);   // 65530 -> 4 wraps
  run(1000);
  CHECK(circuit_check::senseCount() == before + 7);
  endTest(); run(1000);
  CHECK(circuit_check::senseCount() == before + 7);   // no readings outside the check
}
static void sense_pulses_count_from_each_start() {
  start();
  g_pulses = 100; test(TEST_NONE, 0); run(300);
  g_pulses = 130; run(200);
  CHECK(circuit_check::sense().pulses == 30);
  endTest(); run(100);
  g_pulses = 500; test(TEST_NONE, 0); tick();
  CHECK(circuit_check::sense().pulses == 0);
}

// ---- outputs: one part at a time ----
struct Expect { int head, tail; bool left, right, reverse; bool buzzer; int wiper; bool lcd; };
static Expect expectFor(TestPart part, int level) {
  Expect e = {0, 0, false, false, false, false, 0, false};
  switch (part) {
    case TEST_HEADLIGHT: e.head = level; break;
    case TEST_TAIL: e.tail = level; break;
    case TEST_TURN_LEFT: e.left = level > 0; break;
    case TEST_TURN_RIGHT: e.right = level > 0; break;
    case TEST_REVERSE_LIGHT: e.reverse = level > 0; break;
    case TEST_BUZZER: e.buzzer = level > 0; break;
    case TEST_WIPER: e.wiper = level * WIPER_SWEEP_DEG / 100; break;
    case TEST_LCD: e.lcd = level > 0; break;
    default: break;
  }
  return e;
}
// Everything that could be busy is busy first: hazard blinking, a melody playing, the headlight mode on.
static void busyCar() {
  start();
  in.pressed = BTN_HAZARD; tick();
  in.pressed = BTN_HEADLIGHT; tick();
  tick(CUE_LOCKED);
}
static void checkOnly(TestPart part, int level) {
  Expect e = expectFor(part, level);
  if (head() != pwm(e.head) || tail() != pwm(e.tail) || (bool)left() != e.left || (bool)right() != e.right ||
      (bool)reverse() != e.reverse || wiperDeg() != e.wiper) {
    printf("part %d level %d: head %d tail %d left %d right %d reverse %d wiper %d\n", part, level, head(), tail(), left(), right(), reverse(), wiperDeg());
    fails++;
  }
  CHECK(lamps().headlights == (e.head > 0) && lamps().left == e.left && lamps().right == e.right && lamps().reverseLight == e.reverse);
  CHECK(!lamps().hazard && !lamps().highBeam && !lamps().brakeLight);
  bool lcdBlocks = screen().find("LCD TEST") != std::string::npos;
  CHECK(lcdBlocks == e.lcd);
}
static void only_the_commanded_part() {
  const int levels[] = {0, 1, 50, 100};
  for (int part = TEST_NONE; part < TEST_PART_COUNT; part++) {
    for (int level : levels) {
      log().clear();
      busyCar();
      test((TestPart)part, level);
      tick();
      size_t calls = log().size();                  // the melody is cut by now, and the steady tone has started
      run(2000);                                    // longer than the hazard blink period: it never shows
      checkOnly((TestPart)part, level);
      CHECK(log().size() == calls);                 // no tone() call but the steady one
      bool steadyTone = !log().empty() && log().back().hz == TEST_BUZZER_HZ && log().back().ms == 0;
      CHECK(steadyTone == expectFor((TestPart)part, level).buzzer);
      if (fails) { printf("(part %d level %d)\n", part, level); return; }
    }
  }
}
static void buzzer_is_one_steady_tone() {
  start(); log().clear();
  test(TEST_BUZZER, 1); tick();
  uint32_t t = g_millis;
  run(3000);
  REQUIRE(log().size() == 1);
  CHECK(log()[0].atMs == t && log()[0].hz == TEST_BUZZER_HZ && log()[0].ms == 0);
  test(TEST_BUZZER, 100); run(500);
  CHECK(log().size() == 1);                         // the level only switches it
  test(TEST_BUZZER, 0); tick();
  REQUIRE(log().size() == 2);
  CHECK(log()[1].hz == 0 && log()[1].ms == 0);      // noTone
  test(TEST_BUZZER, 1); run(100); test(TEST_TAIL, 1); tick();
  CHECK(log().back().hz == 0 && log().back().ms == 0);   // another part: the tone stops
  endTest(); run(500);
  CHECK(log().back().hz == 0);
}
static void horn_and_melodies_are_silent() {
  start();
  tick(CUE_LOCKED); run(50); log().clear();           // a melody is playing when the check starts
  test(TEST_HEADLIGHT, 100); tick();
  REQUIRE(!log().empty());
  CHECK(log()[0].hz == 0 && log()[0].ms == 0);        // and is cut
  log().clear();
  in.held |= BTN_HORN; in.pressed = 0; run(500);
  tick(CUE_GOODBYE); run(500);
  CHECK(log().empty());
}
static void the_lcd_shows_its_pattern() {
  start();
  test(TEST_LCD, 1); run(500);
  CHECK(screen() == std::string(16, '\xFF') + "|    LCD TEST    ");
  test(TEST_LCD, 0); run(500);
  CHECK(screen().find("LCD TEST") == std::string::npos && screen().find("( o )") != std::string::npos);   // normal content
  test(TEST_HEADLIGHT, 50); run(500);
  CHECK(screen().find("( o )") != std::string::npos);  // other parts leave the LCD alone
}
static void normal_control_returns() {
  start();
  in.pressed = BTN_HAZARD; tick();                    // hazard on
  test(TEST_TAIL, 100); run(1500);
  CHECK(left() == 0 && right() == 0 && tail() == pwm(100) && !lamps().hazard);
  endTest(); run(1500);
  CHECK(lamps().hazard && tail() == 0);
  bool blinked = false;
  for (int i = 0; i < 70; i++) { blinked = blinked || left(); tick(); }
  CHECK(blinked);
}
static void headlights_follow_the_level() {
  start();
  for (int level : {0, 1, 33, 99, 100}) { test(TEST_HEADLIGHT, level); tick(); CHECK(head() == pwm(level)); }
  for (int level : {0, 1, 33, 99, 100}) { test(TEST_TAIL, level); tick(); CHECK(tail() == pwm(level) && head() == 0); }
}
static void wiper_follows_the_level() {
  start();
  for (int level : {0, 25, 50, 100}) { test(TEST_WIPER, level); tick(); CHECK(wiperDeg() == level * WIPER_SWEEP_DEG / 100); }
  endTest(); run(50);
  CHECK(wiperDeg() == 0);
}

int main(int argc, char** argv) {
  struct Scenario { const char* name; void (*run)(); };
  static const Scenario SCENARIOS[] = {
      {"accepted_when_parked_and_linked", accepted_when_parked_and_linked},
      {"refused_ignition", refused_ignition}, {"refused_gear", refused_gear}, {"refused_gear_reverse", refused_gear_reverse},
      {"refused_link", refused_link}, {"refused_reason_order", refused_reason_order},
      {"refusal_ends_with_the_frames", refusal_ends_with_the_frames}, {"ends_when_a_condition_fails", ends_when_a_condition_fails},
      {"ends_when_the_frames_stop", ends_when_the_frames_stop},
      {"sense_readings", sense_readings}, {"sense_pulses_count_from_each_start", sense_pulses_count_from_each_start},
      {"only_the_commanded_part", only_the_commanded_part}, {"buzzer_is_one_steady_tone", buzzer_is_one_steady_tone},
      {"horn_and_melodies_are_silent", horn_and_melodies_are_silent}, {"the_lcd_shows_its_pattern", the_lcd_shows_its_pattern},
      {"normal_control_returns", normal_control_returns}, {"headlights_follow_the_level", headlights_follow_the_level},
      {"wiper_follows_the_level", wiper_follows_the_level},
  };
  for (const Scenario& s : SCENARIOS) {
    if (strcmp(s.name, argv[1]) != 0) continue;
    s.run();
    printf("circuit %s: %s\n", s.name, fails ? "FAILED" : "ok");
    return fails;
  }
  printf("circuit %s: FAILED (unknown scenario)\n", argv[1]);
  return 1;
}
