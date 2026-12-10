// RC racing car, stage 1: Arduino UNO with kit parts, driven from the laptop
// over USB serial (WheelMonitor frames in, status frames out).
//
// The car itself is car.cpp; this file adds what only the board has. Settings: settings.h.
// Link format: wheel_link.h, status_frame.h and console.h.
//
// Safety: the Wire timeout bounds any I2C stall; if it fires, the LCD is
// switched off for good and the car keeps driving. The hardware watchdog resets
// the board if the loop itself stops; after a reset the ESC sees neutral and
// the arming period starts over.

// Libraries are listed here because the build finds them from the sketch file only.
#include <LiquidCrystal_I2C.h>
#include <Servo.h>
#include <Wire.h>
#include <avr/wdt.h>

#include "car.h"

namespace {

constexpr uint8_t WATCHDOG_TIMEOUT = WDTO_250MS;

}  // namespace

// Optiboot already disables the watchdog before starting the sketch. This guard
// covers a board without it (e.g. programmed over ISP), where an armed watchdog
// would reset the board in a loop. Runs before main(), and also saves MCUSR for
// the console's reset line: .noinit is not cleared at startup. The Optiboot that
// ships with the UNO (Arduino AVR core 1.8.x) clears MCUSR itself and keeps no
// copy, so with it the saved flags are 0 and the console says "unknown".
uint8_t resetFlags __attribute__((section(".noinit")));
void clearWatchdogOnStart() __attribute__((naked, used, section(".init3")));
void clearWatchdogOnStart() {
  resetFlags = MCUSR;
  MCUSR = 0;
  wdt_disable();
}

void setup() {
  car::begin(resetFlags);
  wdt_enable(WATCHDOG_TIMEOUT);
}

void loop() {
  car::service();
  wdt_reset();
}
