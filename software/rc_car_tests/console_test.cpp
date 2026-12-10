// Console lines: report order and content, reprint on link-up, change lines, the periodic "#vcc:" and
// "#sense:" lines, the circuit check's "#test:" lines, room check.
// Built twice by run.sh: with the settings as they are and with both stage 2 parts fitted.
#include "Arduino.h"
#include "circuit_check.h"
#include "console.h"
#include "face.h"
#include "settings.h"
#include "sonar.h"
#include "status_frame.h"
#include "supply.h"
#include <avr/io.h>
#include <stdio.h>
#include <string>
#include <vector>
SerialMock Serial;
static uint8_t g_lcdAddress = 0x27, g_stray = 0;
static bool g_lcdTimedOut = false, g_lcdSilent = false, g_rearNoEcho = false, g_frontNoEcho = false;
static uint16_t g_vccMv = 4870, g_vccCount = 0, g_testStatus = 0, g_senseCount = 0;
static TestRefusal g_refusal = REFUSED_NONE;
static TestSense g_sense = {};
namespace face {
uint8_t lcdAddress() { return g_lcdAddress; }
bool lcdTimedOut() { return g_lcdTimedOut; }
uint8_t strayAddress() { return g_stray; }
bool lcdSilent() { return g_lcdSilent; }
}
namespace sonar { bool notAnswering(SonarId id) { return id == SONAR_REAR ? g_rearNoEcho : g_frontNoEcho; } }
namespace supply { uint16_t millivolts() { return g_vccMv; } uint16_t measurements() { return g_vccCount; } }
namespace circuit_check {
uint16_t status() { return g_testStatus; }
TestRefusal refusal() { return g_refusal; }
uint16_t senseCount() { return g_senseCount; }
const TestSense& sense() { return g_sense; }
}

static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
typedef std::vector<std::string> Lines;

// Calls service() `ticks` times and returns what was printed, one entry per line. Every call prints
// at most one line, and every line is "#", printable ASCII, CR LF.
static Lines run(int ticks, bool alive) {
  Lines out;
  for (int i = 0; i < ticks; i++) {
    Serial.tx.clear();
    console::service(alive);
    if (Serial.tx.empty()) continue;
    std::string line(Serial.tx.begin(), Serial.tx.end());
    CHECK(line.size() >= 4 && line[0] == '#' && line.substr(line.size() - 2) == "\r\n" && line.size() <= CONSOLE_LINE_MAX_BYTES);
    for (size_t k = 0; k + 2 < line.size(); k++) CHECK(line[k] >= 0x20 && line[k] <= 0x7E);
    out.push_back(line.substr(0, line.size() - 2));
  }
  return out;
}
static void begin(uint8_t flags = 1 << PORF) {
  g_lcdAddress = 0x27; g_stray = 0; g_lcdTimedOut = g_lcdSilent = g_rearNoEcho = g_frontNoEcho = false;
  g_vccMv = 4870; g_testStatus = 0; g_refusal = REFUSED_NONE; g_sense = TestSense();   // the counters only ever count on
  Serial.room = 64;
  console::begin(flags);
}
static std::string version() {
  return std::string("#RC-CAR ") + SKETCH_VERSION + (HAS_FRONT_SONAR ? " front=1" : " front=0") + (HAS_WHEEL_SPEED ? " speed=1" : " speed=0");
}
// The whole report for the given state lines.
static Lines report(const char* reset, const char* lcd, const char* rear, const char* front) {
  Lines r = {version(), std::string("#reset: ") + reset, std::string("#lcd: ") + lcd, std::string("#rear sonar: ") + rear};
  if (HAS_FRONT_SONAR) r.push_back(std::string("#front sonar: ") + front);
  r.push_back("#vcc: 4870 mV");
  return r;
}

int main() {
  // boot report: one line per tick, in this order, then silence
  begin();
  { Lines l = run(1, false); CHECK(l.size() == 1 && l[0] == version()); }
  { Lines all = report("power-on", "0x27", "ok", "ok"); Lines l = run(10, false); CHECK(l == Lines(all.begin() + 1, all.end())); }
  CHECK(run(500, false).empty());                       // not periodic, link down or not
  begin();
  CHECK(run(10, false) == report("power-on", "0x27", "ok", "ok"));
  // the same lines identify the sketch: exact text
  if (!HAS_FRONT_SONAR && !HAS_WHEEL_SPEED) CHECK(version() == "#RC-CAR 2026.12.11.1 front=0 speed=0");
  // the longest line a sketch can print must fit the room check
  CHECK(CONSOLE_LINE_MAX_BYTES == std::string("#sense: pot=1023 light=1023 rear=400 front=400 pulses=65535\r\n").size());

  // reset causes
  struct Cause { uint8_t flags; const char* text; };
  const Cause causes[] = {{1 << PORF, "power-on"}, {1 << EXTRF, "external"}, {1 << BORF, "brown-out"}, {1 << WDRF, "watchdog"},
                          {0, "unknown"}, {(1 << PORF) | (1 << BORF), "power-on"}, {(1 << PORF) | (1 << EXTRF), "power-on"}, {(1 << EXTRF) | (1 << BORF), "external"}, {(1 << EXTRF) | (1 << WDRF), "external"},
                          {(1 << BORF) | (1 << WDRF), "brown-out"}};
  for (const Cause& c : causes) { begin(c.flags); CHECK(run(10, false) == report(c.text, "0x27", "ok", "ok")); }

  // LCD states in the report
  begin(); g_lcdAddress = 0x3F; CHECK(run(10, false) == report("power-on", "0x3F", "ok", "ok"));
  begin(); g_lcdAddress = 0;    CHECK(run(10, false) == report("power-on", "none (no I2C device)", "ok", "ok"));
  begin(); g_lcdAddress = 0; g_stray = 0x20; CHECK(run(10, false) == report("power-on", "none (0x20 answers)", "ok", "ok"));
  begin(); g_lcdAddress = 0; g_stray = 0x08; CHECK(run(10, false) == report("power-on", "none (0x8 answers)", "ok", "ok"));
  begin(); g_lcdAddress = 0x3F; g_lcdSilent = true; CHECK(run(10, false) == report("power-on", "0x3F no answer", "ok", "ok"));
  begin(); g_lcdAddress = 0; g_stray = 0x20; g_lcdTimedOut = true; CHECK(run(10, false) == report("power-on", "i2c timeout, off", "ok", "ok"));
  begin(); g_lcdAddress = 0x27; g_lcdTimedOut = true; CHECK(run(10, false) == report("power-on", "i2c timeout, off", "ok", "ok"));

  // link up reprints the report, once; a link that stays up or goes down prints nothing more
  begin(); run(10, false);
  CHECK(run(3, true).size() == 3);                      // the report is under way, one line per tick
  CHECK(run(10, true).size() == report("", "", "", "").size() - 3);   // the test lines are not part of the report
  CHECK(run(500, true).empty());
  CHECK(run(500, false).empty());                       // link down: nothing
  CHECK(run(10, true) == report("power-on", "0x27", "ok", "ok"));   // up again: the whole report
  // link comes up in the same tick the boot report is still printing: it starts over, no half report
  begin(); run(2, false);
  { Lines l = run(10, true); CHECK(l == report("power-on", "0x27", "ok", "ok")); }
  // reprint shows the state of that moment
  begin(); run(10, false); g_rearNoEcho = true; run(1, false); g_lcdTimedOut = true; run(10, false);
  CHECK(run(10, true) == report("power-on", "i2c timeout, off", "no echo", "ok"));

  // changes: one line when a state changes, none while it stays
  begin(); run(10, true);
  g_rearNoEcho = true;
  CHECK(run(1, true) == Lines({"#rear sonar: no echo"}));
  CHECK(run(100, true).empty());
  g_rearNoEcho = false;
  CHECK(run(1, true) == Lines({"#rear sonar: ok"}));
  g_rearNoEcho = true; run(1, true); g_rearNoEcho = false;
  CHECK(run(1, true) == Lines({"#rear sonar: ok"}));
  if (HAS_FRONT_SONAR) {
    g_frontNoEcho = true;  CHECK(run(1, true) == Lines({"#front sonar: no echo"}));
    CHECK(run(100, true).empty());
    g_frontNoEcho = false; CHECK(run(1, true) == Lines({"#front sonar: ok"}));
  } else {
    g_frontNoEcho = true;  CHECK(run(100, true).empty());   // not fitted: not watched
    g_frontNoEcho = false;
  }
  g_lcdTimedOut = true;
  CHECK(run(1, true) == Lines({"#lcd: i2c timeout, off"}));
  CHECK(run(100, true).empty());
  // two changes at once: one line per tick, each state once
  begin(); run(10, true);
  g_rearNoEcho = true; g_lcdTimedOut = true;
  CHECK(run(5, true) == Lines({"#lcd: i2c timeout, off", "#rear sonar: no echo"}));
  // a change while the report is printing is not printed twice
  begin(); run(2, true);                                 // version, reset printed
  g_rearNoEcho = true;
  { Lines l = run(10, true);
    Lines want = {"#lcd: 0x27", "#rear sonar: no echo"};
    if (HAS_FRONT_SONAR) want.push_back("#front sonar: ok");
    want.push_back("#vcc: 4870 mV");
    CHECK(l == want); }
  // changes need a link-independent report, too: a change with the link down is still one line
  begin(); run(10, false); g_rearNoEcho = true;
  CHECK(run(3, false) == Lines({"#rear sonar: no echo"}));

  // LCD liveness: a silent backpack is one line, its recovery another; a stalled bus wins over both
  begin(); run(10, true);
  g_lcdSilent = true;
  CHECK(run(1, true) == Lines({"#lcd: 0x27 no answer"}));
  CHECK(run(200, true).empty());
  g_lcdSilent = false;
  CHECK(run(1, true) == Lines({"#lcd: 0x27"}));
  g_lcdSilent = true; run(1, true); g_lcdTimedOut = true;
  CHECK(run(1, true) == Lines({"#lcd: i2c timeout, off"}));

  // supply: one line per measurement, with the value of that moment, and none in between
  begin(); run(10, true);
  CHECK(run(500, true).empty());
  g_vccMv = 4412; g_vccCount++;
  CHECK(run(5, true) == Lines({"#vcc: 4412 mV"}));
  CHECK(run(500, true).empty());
  g_vccMv = 5003; g_vccCount++;
  CHECK(run(5, true) == Lines({"#vcc: 5003 mV"}));
  g_vccMv = 3999;
  CHECK(run(500, true).empty());                        // the value alone does not print a line
  g_vccCount = 0xFFFF; run(5, true); g_vccCount = 0;    // the counter wraps
  CHECK(run(5, true) == Lines({"#vcc: 3999 mV"}));
  begin(); run(10, false); g_vccMv = 4100; g_vccCount++;   // link down: still printed
  CHECK(run(3, false) == Lines({"#vcc: 4100 mV"}));

  // circuit check: #test lines on change, a refusal once per run, #sense with every reading
  begin(); run(10, true);
  g_testStatus = 0x8000 | (TEST_HEADLIGHT << 8) | 80;
  CHECK(run(1, true) == Lines({"#test: on 1 80"}));
  CHECK(run(100, true).empty());
  g_testStatus = 0x8000 | (TEST_HEADLIGHT << 8) | 100;
  CHECK(run(1, true) == Lines({"#test: on 1 100"}));
  g_testStatus = 0x8000 | (TEST_LCD << 8) | 1;
  CHECK(run(1, true) == Lines({"#test: on 10 1"}));
  g_testStatus = 0x8000;
  CHECK(run(1, true) == Lines({"#test: on 0 0"}));
  g_testStatus = 0;
  CHECK(run(1, true) == Lines({"#test: off"}));
  CHECK(run(100, true).empty());
  const char* why[] = {"", "ignition", "gear", "link"};
  for (int r = REFUSED_IGNITION; r <= REFUSED_LINK; r++) {
    g_refusal = (TestRefusal)r;
    CHECK(run(1, true) == Lines({std::string("#test: refused ") + why[r]}));
    CHECK(run(100, true).empty());                      // frames keep coming: no repeat
    g_refusal = REFUSED_NONE;
    CHECK(run(100, true).empty());                      // the refusal ending prints nothing
  }
  g_refusal = REFUSED_GEAR; run(1, true); g_refusal = REFUSED_IGNITION;
  CHECK(run(1, true) == Lines({"#test: refused ignition"}));   // another reason is a new line
  g_refusal = REFUSED_NONE; run(1, true);
  g_refusal = REFUSED_IGNITION;
  CHECK(run(1, true) == Lines({"#test: refused ignition"}));   // a new run of refused frames prints again
  begin(); run(10, true);
  g_sense = {512, 1023, 37, DISTANCE_NONE, 5}; g_senseCount++;
  CHECK(run(3, true) == Lines({HAS_FRONT_SONAR ? (HAS_WHEEL_SPEED ? "#sense: pot=512 light=1023 rear=37 front=- pulses=5" : "#sense: pot=512 light=1023 rear=37 front=- pulses=x")
                                               : (HAS_WHEEL_SPEED ? "#sense: pot=512 light=1023 rear=37 front=x pulses=5" : "#sense: pot=512 light=1023 rear=37 front=x pulses=x")}));
  CHECK(run(100, true).empty());
  g_sense = {0, 0, DISTANCE_NONE, 400, 65535}; g_senseCount++;
  { Lines l = run(3, true); CHECK(l.size() == 1);
    std::string want = std::string("#sense: pot=0 light=0 rear=- front=") + (HAS_FRONT_SONAR ? "400" : "x") + " pulses=" + (HAS_WHEEL_SPEED ? "65535" : "x");
    CHECK(l[0] == want); }
  g_sense = {1023, 1023, 400, 400, 65535}; g_senseCount++;   // the longest line fits the room check, no more
  Serial.room = CONSOLE_LINE_MAX_BYTES;
  CHECK(run(3, true).size() == 1);
  g_senseCount++; Serial.room = CONSOLE_LINE_MAX_BYTES - 1;
  CHECK(run(3, true).empty());
  Serial.room = 64;
  CHECK(run(3, true).size() == 1);

  // no room: nothing is printed (a line is never split), it is printed when there is
  begin();
  Serial.room = CONSOLE_LINE_MAX_BYTES - 1;
  CHECK(run(20, false).empty());
  Serial.room = CONSOLE_LINE_MAX_BYTES;
  CHECK(run(1, false) == Lines({version()}));
  Serial.room = 0; g_rearNoEcho = true;
  CHECK(run(20, false).empty());
  Serial.room = 64;
  { Lines all = report("power-on", "0x27", "no echo", "ok"); CHECK(run(10, false) == Lines(all.begin() + 1, all.end())); }

  printf("console%s: %s\n", HAS_FRONT_SONAR ? " (parts fitted)" : "", fails ? "FAILED" : "ok");
  return fails;
}
