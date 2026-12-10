#include "face.h"

#include <LiquidCrystal_I2C.h>
#include <Wire.h>
#include <avr/pgmspace.h>

#include "period.h"
#include "settings.h"

namespace {

constexpr uint8_t COLS = 16;
constexpr uint8_t ROWS = 2;
constexpr uint8_t CELLS = COLS * ROWS;
constexpr uint8_t ROW_ADDRESS[ROWS] = {0x00, 0x40};  // HD44780 display RAM address of each row's first cell

// HD44780 start in 4-bit mode (datasheet, figure 24): the nibbles 3, 3, 3, 2 as two commands, with
// the wait after the second. It brings the controller to 4-bit mode from any state: just powered
// (8-bit), already in 4-bit mode, or halfway through a byte after the board restarted mid-write.
constexpr uint8_t START_NIBBLES_3_3 = 0x33;
constexpr uint16_t START_WAIT_US = 4500;
constexpr uint8_t START_NIBBLES_3_2 = 0x32;

// ASCII only, except the test pattern's full block (0xFF in the HD44780 ROM): the ROM varies for
// backslash and tilde.
#define BLOCKS "\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF\xFF"
#define EYES(pupil) "  (" pupil ")  (" pupil ")  "

const char FACES[FACE_KIND_COUNT][ROWS][COLS + 1] PROGMEM = {
    /* FACE_LOST  */ {EYES(" x "), "      ....      "},
    /* FACE_BRAKE */ {EYES(" O "), "       oo       "},
    /* FACE_BACK  */ {EYES(" < "), "       --       "},
    /* FACE_FAST  */ {EYES(" ^ "), "       :D       "},
    /* FACE_LEFT  */ {EYES("o  "), "       __       "},
    /* FACE_RIGHT */ {EYES("  o"), "       __       "},
    /* FACE_IDLE  */ {EYES(" o "), "       __       "},
    /* FACE_BLINK */ {EYES(" - "), "       __       "},
    /* FACE_GREETING: never read, the text is in message[] */ {"", ""},
    /* FACE_TEST  */ {BLOCKS, "    LCD TEST    "},
};

LiquidCrystal_I2C* lcd = nullptr;  // stays null when no backpack answered at boot
uint8_t address = 0;
uint8_t stray = 0;
bool timedOut = false;
bool silent = false;
bool starting = false;  // answers again after being silent; started at startAtMs
uint32_t startAtMs = 0;
uint8_t probeMisses = 0;
Period probePeriod(LCD_PROBE_PERIOD_MS);
char shown[CELLS];
FaceKind wanted = FACE_IDLE;
char message[CELLS];  // the text of FACE_GREETING, in RAM because the caller's text is
uint8_t scanFrom = 0;
int8_t cursor = -1;  // cell the LCD address counter points at, -1 = unknown

char wantedChar(uint8_t cell) {
  if (wanted == FACE_GREETING) return message[cell];
  return pgm_read_byte(&FACES[wanted][cell / COLS][cell % COLS]);
}

void centre(char* row, const char* text) {
  uint8_t n = min(strlen(text), static_cast<size_t>(COLS));
  memset(row, ' ', COLS);
  memcpy(row + (COLS - n) / 2, text, n);
}

void write(uint8_t cell, char c) {
  if (cell != cursor) lcd->command(LCD_SETDDRAMADDR | (ROW_ADDRESS[cell / COLS] + cell % COLS));
  lcd->write(c);
  shown[cell] = c;
  // The address counter runs on within a line but does not wrap to the next.
  cursor = (cell % COLS == COLS - 1) ? -1 : cell + 1;
}

bool answers(uint8_t candidate) {
  Wire.beginTransmission(candidate);
  return Wire.endTransmission() == 0;
}

// First address in the scan range that answers, 0 if none does.
uint8_t scanBus() {
  for (uint8_t candidate = I2C_SCAN_FIRST; candidate <= I2C_SCAN_LAST; candidate++) {
    if (answers(candidate)) return candidate;
  }
  return 0;
}

// Checked after every bus use. The LCD stays off for good once the bus stalled.
void checkTimeout() {
  if (!Wire.getWireTimeoutFlag()) return;
  lcd = nullptr;
  timedOut = true;
}

// About 15 ms of I2C and waits. The library's own start (init(), begin()) is not used: it waits
// a second, four times the watchdog's timeout, so the backpack could never be started again while
// the car runs. Only command(), clear(), backlight() and write() are used for the same reason:
// the library's other calls read settings that only begin() sets.
void startLcd() {
  lcd->backlight();  // every later write carries the backlight bit
  lcd->command(START_NIBBLES_3_3);
  delayMicroseconds(START_WAIT_US);
  lcd->command(START_NIBBLES_3_2);
  lcd->command(LCD_FUNCTIONSET | LCD_4BITMODE | LCD_2LINE | LCD_5x8DOTS);
  lcd->command(LCD_DISPLAYCONTROL | LCD_DISPLAYON | LCD_CURSOROFF | LCD_BLINKOFF);
  lcd->clear();
  lcd->command(LCD_ENTRYMODESET | LCD_ENTRYLEFT | LCD_ENTRYSHIFTDECREMENT);
  memset(shown, ' ', sizeof(shown));
  cursor = 0;
  starting = false;
  checkTimeout();
}

// A silent backpack is not written to. When it answers again it lost its state with its power,
// so it is started again once its controller is past its power-up time.
void probe(uint32_t now) {
  bool found = answers(address);
  checkTimeout();
  if (lcd == nullptr) return;
  probeMisses = found ? 0 : min(probeMisses + 1, static_cast<int>(LCD_PROBE_MISSES));
  bool wasSilent = silent;
  silent = probeMisses >= LCD_PROBE_MISSES;
  if (!wasSilent || silent) return;
  starting = true;
  startAtMs = now + LCD_POWER_UP_MS;
}

}  // namespace

namespace face {

// Wire must already be started. Without an LCD the car runs on and refresh()
// does nothing. A Wire timeout stops LCD updates for good, leaving the last
// face shown: the bus is not touched again, because the car matters more than
// its face.
void begin() {
  for (uint8_t candidate : LCD_I2C_ADDRESSES) {
    bool found = answers(candidate);
    checkTimeout();
    if (timedOut) return;
    if (!found) continue;
    address = candidate;
    lcd = new LiquidCrystal_I2C(address, COLS, ROWS);
    startLcd();  // the board's own power-up wait has covered the controller's
    return;
  }
  stray = scanBus();
  checkTimeout();
  if (timedOut) stray = 0;
}

void show(FaceKind kind) { wanted = kind; }

void setMessage(const char* line1, const char* line2) {
  centre(message, line1);
  centre(message + COLS, line2);
}

void refresh() {
  if (lcd == nullptr) return;
  uint32_t now = millis();
  if (probePeriod.due(now)) probe(now);
  if (lcd != nullptr && starting && !silent && static_cast<int32_t>(now - startAtMs) >= 0) startLcd();
  if (lcd == nullptr || silent || starting) return;
  uint8_t budget = LCD_CHARS_PER_LOOP;
  for (uint8_t n = 0; n < CELLS && budget > 0 && lcd != nullptr; n++) {
    uint8_t cell = (scanFrom + n) % CELLS;
    char c = wantedChar(cell);
    if (c == shown[cell]) continue;
    write(cell, c);
    scanFrom = (cell + 1) % CELLS;
    budget--;
    checkTimeout();
  }
}

uint8_t lcdAddress() { return address; }
bool lcdTimedOut() { return timedOut; }
uint8_t strayAddress() { return stray; }
bool lcdSilent() { return silent; }

}  // namespace face
