#include "console.h"

#include <avr/io.h>

#include "circuit_check.h"
#include "face.h"
#include "settings.h"
#include "sonar.h"
#include "status_frame.h"
#include "supply.h"

namespace {

// An LCD state is its kind in the high byte and an I2C address in the low byte, if the kind has one.
constexpr uint16_t LCD_NONE = 0x000;     // low byte: another device that answered the scan, or 0
constexpr uint16_t LCD_IN_USE = 0x100;   // low byte: the backpack's address
constexpr uint16_t LCD_TIMEOUT = 0x200;
constexpr uint16_t LCD_SILENT = 0x300;   // low byte: the backpack's address
constexpr uint8_t SONAR_OK = 0;
constexpr uint8_t SONAR_NO_ECHO = 1;

using Text = const __FlashStringHelper*;

void endLine() { Serial.print(F("\r\n")); }

// ---------- Lines ----------

void printVersion(uint16_t) {
  Serial.print(F("#RC-CAR "));
  Serial.print(reinterpret_cast<Text>(SKETCH_VERSION));
  Serial.print(F(" front="));
  Serial.print(static_cast<int>(HAS_FRONT_SONAR));
  Serial.print(F(" speed="));
  Serial.print(static_cast<int>(HAS_WHEEL_SPEED));
  endLine();
}

// MCUSR bits as found at start. They are not cleared by themselves, so several
// can be set; the first match in the datasheet's order wins.
const char TEXT_POWER_ON[] PROGMEM = "power-on";
const char TEXT_EXTERNAL[] PROGMEM = "external";
const char TEXT_BROWN_OUT[] PROGMEM = "brown-out";
const char TEXT_WATCHDOG[] PROGMEM = "watchdog";
const char TEXT_UNKNOWN[] PROGMEM = "unknown";  // the bootloader had already cleared MCUSR

struct ResetCause {
  uint8_t mask;
  const char* text;
};
const ResetCause RESET_CAUSES[] = {
    {_BV(PORF), TEXT_POWER_ON}, {_BV(EXTRF), TEXT_EXTERNAL}, {_BV(BORF), TEXT_BROWN_OUT}, {_BV(WDRF), TEXT_WATCHDOG},
};
uint8_t resetFlags = 0;

void printReset(uint16_t) {
  const char* text = TEXT_UNKNOWN;
  for (const ResetCause& c : RESET_CAUSES) {
    if (resetFlags & c.mask) {
      text = c.text;
      break;
    }
  }
  Serial.print(F("#reset: "));
  Serial.print(reinterpret_cast<Text>(text));
  endLine();
}

void printAddress(uint8_t address) {
  Serial.print(F("0x"));
  Serial.print(address, HEX);
}

void printNone(uint8_t stray) {
  Serial.print(F("none ("));
  if (stray == 0) {
    Serial.print(F("no I2C device"));
  } else {
    printAddress(stray);
    Serial.print(F(" answers"));
  }
  Serial.print(F(")"));
}
void printInUse(uint8_t address) { printAddress(address); }
void printTimeout(uint8_t) { Serial.print(F("i2c timeout, off")); }
void printSilent(uint8_t address) {
  printAddress(address);
  Serial.print(F(" no answer"));
}
// Indexed by the kind in the high byte of the state.
void (*const LCD_TEXT[])(uint8_t address) = {printNone, printInUse, printTimeout, printSilent};

void printLcd(uint16_t state) {
  Serial.print(F("#lcd: "));
  LCD_TEXT[state >> 8](state & 0xFF);
  endLine();
}

void printSonar(Text name, uint16_t state) {
  Serial.print(F("#"));
  Serial.print(name);
  Serial.print(F(" sonar: "));
  Serial.print(state == SONAR_OK ? F("ok") : F("no echo"));
  endLine();
}

void printRearSonar(uint16_t state) { printSonar(F("rear"), state); }
void printFrontSonar(uint16_t state) { printSonar(F("front"), state); }

void printVcc(uint16_t) {
  Serial.print(F("#vcc: "));
  Serial.print(supply::millivolts());
  Serial.print(F(" mV"));
  endLine();
}

void printTest(uint16_t state) {
  if (state == 0) {
    Serial.print(F("#test: off"));
    return endLine();
  }
  Serial.print(F("#test: on "));
  Serial.print((state >> 8) & 0x7F);
  Serial.print(F(" "));
  Serial.print(state & 0xFF);
  endLine();
}

// Indexed by TestRefusal; a refusal that ends prints nothing.
const char TEXT_IGNITION[] PROGMEM = "ignition";
const char TEXT_GEAR[] PROGMEM = "gear";
const char TEXT_LINK[] PROGMEM = "link";
const char* const REFUSAL_TEXT[] = {nullptr, TEXT_IGNITION, TEXT_GEAR, TEXT_LINK};

void printRefusal(uint16_t state) {
  if (state == REFUSED_NONE) return;
  Serial.print(F("#test: refused "));
  Serial.print(reinterpret_cast<Text>(REFUSAL_TEXT[state]));
  endLine();
}

// A distance for the sense line: the number, "-" for no echo, "x" for a sensor that is not fitted.
void printDistance(bool fitted, uint16_t cm) {
  if (!fitted) {
    Serial.print(F("x"));
    return;
  }
  if (cm == DISTANCE_NONE) {
    Serial.print(F("-"));
    return;
  }
  Serial.print(cm);
}

void printSense(uint16_t) {
  const TestSense& s = circuit_check::sense();
  Serial.print(F("#sense: pot="));
  Serial.print(s.pot);
  Serial.print(F(" light="));
  Serial.print(s.light);
  Serial.print(F(" rear="));
  printDistance(true, s.rearCm);
  Serial.print(F(" front="));
  printDistance(HAS_FRONT_SONAR, s.frontCm);
  Serial.print(F(" pulses="));
  if (HAS_WHEEL_SPEED) Serial.print(s.pulses);
  else Serial.print(F("x"));
  endLine();
}

// ---------- States ----------

uint16_t constantState() { return 0; }
uint16_t lcdState() {
  if (face::lcdTimedOut()) return LCD_TIMEOUT;
  if (face::lcdAddress() == 0) return LCD_NONE | face::strayAddress();
  return (face::lcdSilent() ? LCD_SILENT : LCD_IN_USE) | face::lcdAddress();
}
uint16_t rearState() { return sonar::notAnswering(SONAR_REAR) ? SONAR_NO_ECHO : SONAR_OK; }
uint16_t frontState() { return sonar::notAnswering(SONAR_FRONT) ? SONAR_NO_ECHO : SONAR_OK; }
uint16_t refusalState() { return circuit_check::refusal(); }

// One line per entry. A line is printed on its own when state() differs from the state
// its last line showed. `inReport` lines also come, in this order, in the report after boot
// and link-up (the report always comes first, so `reported` is set before it is compared);
// lines with a constant state only ever appear in the report. A state that counts
// measurements makes its line periodic.
struct Watch {
  bool fitted;
  bool inReport;
  uint16_t (*state)();
  void (*print)(uint16_t state);
  uint16_t reported;
};
Watch WATCHES[] = {
    {true, true, constantState, printVersion, 0},
    {true, true, constantState, printReset, 0},
    {true, true, lcdState, printLcd, 0},
    {true, true, rearState, printRearSonar, 0},
    {HAS_FRONT_SONAR, true, frontState, printFrontSonar, 0},
    {true, true, supply::measurements, printVcc, 0},
    {true, false, circuit_check::status, printTest, 0},
    {true, false, refusalState, printRefusal, 0},
    {true, false, circuit_check::senseCount, printSense, 0},
};
constexpr uint8_t WATCH_COUNT = sizeof(WATCHES) / sizeof(WATCHES[0]);

uint8_t reportNext = WATCH_COUNT;  // index of the next report line; WATCH_COUNT = report done
bool wasAlive = false;

void printWatch(Watch& w) {
  uint16_t state = w.state();
  w.print(state);
  w.reported = state;
}

void printReportLine() {
  while (reportNext < WATCH_COUNT && !(WATCHES[reportNext].fitted && WATCHES[reportNext].inReport)) reportNext++;
  if (reportNext == WATCH_COUNT) return;
  printWatch(WATCHES[reportNext++]);
}

void printChange() {
  for (Watch& w : WATCHES) {
    if (!w.fitted || w.state() == w.reported) continue;
    return printWatch(w);
  }
}

}  // namespace

namespace console {

void begin(uint8_t flags) {
  resetFlags = flags;
  reportNext = 0;
  wasAlive = false;
}

void service(bool linkAlive) {
  if (linkAlive && !wasAlive) reportNext = 0;
  wasAlive = linkAlive;
  if (Serial.availableForWrite() < CONSOLE_LINE_MAX_BYTES) return;
  if (reportNext < WATCH_COUNT) return printReportLine();
  printChange();
}

}  // namespace console
