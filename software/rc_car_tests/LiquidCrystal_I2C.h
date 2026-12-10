#pragma once
#include "Arduino.h"
// g_flagAfterWrites: the Wire timeout flag is raised by the Nth character written (0 = never).
extern int g_lcdAddr, g_lcdWrites, g_flagAfterWrites; extern bool g_timeoutFlag;
// g_screen: what the LCD shows, 2 rows of 16 characters (updated by setCursor() and write()).
extern char g_screen[2][17];
// The library's command values the sketch uses.
#define LCD_CLEARDISPLAY 0x01
#define LCD_ENTRYMODESET 0x04
#define LCD_DISPLAYCONTROL 0x08
#define LCD_FUNCTIONSET 0x20
#define LCD_SETDDRAMADDR 0x80
#define LCD_ENTRYLEFT 0x02
#define LCD_ENTRYSHIFTDECREMENT 0x00
#define LCD_DISPLAYON 0x04
#define LCD_CURSOROFF 0x00
#define LCD_BLINKOFF 0x00
#define LCD_4BITMODE 0x00
#define LCD_2LINE 0x08
#define LCD_5x8DOTS 0x00
// Controller starts so far (the 0x33 command that begins one): a backpack that lost power needs one.
inline int& lcdStarts() { static int n; return n; }
struct LiquidCrystal_I2C {
  int row = 0, col = 0;
  LiquidCrystal_I2C(uint8_t a, uint8_t, uint8_t) { g_lcdAddr = a; }
  void backlight() {} void clear() { memset(g_screen, 0x20, sizeof(g_screen)); row = col = 0; }
  // A display RAM address: row 0 starts at 0x00, row 1 at 0x40.
  void command(uint8_t c) {
    if (c == 0x33) lcdStarts()++;
    if (c & LCD_SETDDRAMADDR) { row = (c & 0x40) ? 1 : 0; col = c & 0x3F; }
  }
  size_t write(uint8_t ch) { if (++g_lcdWrites == g_flagAfterWrites) g_timeoutFlag = true; if (col < 16) g_screen[row][col++] = ch; return 1; }
};
