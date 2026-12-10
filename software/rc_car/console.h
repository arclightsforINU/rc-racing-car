// Short text lines for a person reading the serial line, between the status
// frames: "#" + printable ASCII + CR LF. The laptop skips them when it parses
// frames. The state report is printed after boot and every time the link comes
// up (a Bluetooth link does not reset the board); after that a line is printed
// when a watched state changes, and the "#vcc:" and "#sense:" lines repeat.
//
//   #RC-CAR <version> front=<0|1> speed=<0|1>
//   #reset: <power-on|external|brown-out|watchdog|unknown>
//   #lcd: <0x27|0x3F>                       backpack in use
//   #lcd: <0x27|0x3F> no answer             unplugged or powered off since boot; the same line
//                                           without "no answer" follows when it answers again
//   #lcd: none (<0x20> answers)             no listed address answered at boot, but this one did
//   #lcd: none (no I2C device)              nothing answered on the bus
//   #lcd: i2c timeout, off
//   #rear sonar: <ok|no echo>
//   #front sonar: <ok|no echo>              (only with a front sonar fitted)
//   #vcc: <mV> mV                           logic supply, every VCC_PERIOD_MS and in the report
// Circuit check (circuit_check.h; not part of the report):
//   #test: on <part> <level>                when the commanded part (TestPart number) or level changes
//   #test: refused <ignition|gear|link>     once per refused test frame run
//   #test: off                              no test frame for LINK_TIMEOUT_MS, or a condition failed
//   #sense: pot=<0-1023> light=<0-1023> rear=<cm|-> front=<cm|-|x> pulses=<n|x>
//                                           every TEST_SENSE_PERIOD_MS while on; - no echo, x not fitted
#pragma once
#include <Arduino.h>

namespace console {

// `resetFlags` is MCUSR as the sketch found it at start (0 if the bootloader
// had already cleared it). Starts the boot report.
void begin(uint8_t resetFlags);

// Call once per tick, after the status frame. Prints at most one line, and only
// if the serial buffer has room for it, so it never blocks.
void service(bool linkAlive);

}  // namespace console
