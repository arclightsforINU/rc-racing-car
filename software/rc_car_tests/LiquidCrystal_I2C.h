#pragma once
#include "Arduino.h"
// g_flagAfterWrites: the Wire timeout flag is raised by the Nth character written (0 = never).
extern int g_lcdAddr, g_lcdWrites, g_flagAfterWrites; extern bool g_timeoutFlag;
// g_screen: what the LCD shows, 2 rows of 16 characters (updated by setCursor() and write()).
extern char g_screen[2][17];
// init() calls so far: a backpack that lost power needs one.
inline int& lcdInits() { static int n; return n; }
struct LiquidCrystal_I2C {
  int row = 0, col = 0;
  LiquidCrystal_I2C(uint8_t a, uint8_t, uint8_t) { g_lcdAddr = a; }
  void init() { lcdInits()++; } void backlight() {} void clear() { memset(g_screen, 0x20, sizeof(g_screen)); } void setCursor(int c, int r) { col = c; row = r; }
  size_t write(uint8_t ch) { if (++g_lcdWrites == g_flagAfterWrites) g_timeoutFlag = true; if (col < 16) g_screen[row][col++] = ch; return 1; }
};
