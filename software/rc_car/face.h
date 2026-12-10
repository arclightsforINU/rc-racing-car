// Driver face on the 1602 I2C LCD. Only changed characters are written, a
// bounded number per refresh(), so the control loop is never held up.
#pragma once
#include <Arduino.h>

enum FaceKind : uint8_t {
  FACE_LOST,
  FACE_BRAKE,
  FACE_BACK,
  FACE_FAST,
  FACE_LEFT,
  FACE_RIGHT,
  FACE_IDLE,
  FACE_BLINK,
  FACE_GREETING,  // the text given to showMessage()
  FACE_TEST,      // circuit check pattern: a row of full blocks, then "LCD TEST"
  FACE_KIND_COUNT,
};

namespace face {

void begin();
void show(FaceKind kind);
// Sets the text FACE_GREETING shows: two lines, each centred on the line and cut
// to its width. Does not change what is on the LCD until show(FACE_GREETING).
void setMessage(const char* line1, const char* line2);
// Writes up to LCD_CHARS_PER_LOOP changed characters. About once per LCD_PROBE_PERIOD_MS it
// also probes the backpack (see lcdSilent()); no characters are written while it is silent.
void refresh();

// The I2C address of the backpack that answered at boot, 0 if none did.
uint8_t lcdAddress();
// When no backpack in LCD_I2C_ADDRESSES answered at boot: the lowest other address on the bus
// that did (found by one scan of I2C_SCAN_FIRST..I2C_SCAN_LAST), 0 if none. Always 0 otherwise.
uint8_t strayAddress();
// True while LCD_PROBE_MISSES probes in a row got no answer from the backpack. This turns false
// when a probe answers again; the backpack is started again LCD_POWER_UP_MS later.
bool lcdSilent();
// True once a Wire timeout has switched the LCD off for good.
bool lcdTimedOut();

}  // namespace face
