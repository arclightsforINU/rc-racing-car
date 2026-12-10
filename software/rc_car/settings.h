// Settings table for the car sketch. Installed parts, pins and every tunable
// value live here; the logic files contain no numbers of their own.
#pragma once
#include <Arduino.h>

#include "car_types.h"

// ---------- Installed parts ----------
// Stage 1 (kit parts only): front sonar and wheel speed are not fitted.
constexpr bool HAS_FRONT_SONAR = false;  // second HC-SR04, echo on D12, shares Trig D8
constexpr bool HAS_WHEEL_SPEED = false;  // TCRT5000 on D2 (display only)

// ---------- Pins ----------
constexpr uint8_t PIN_WHEEL_SPEED   = 2;   // must be an INT0 pin
constexpr uint8_t PIN_WIPER         = 3;
constexpr uint8_t PIN_TURN_LEFT     = 4;
constexpr uint8_t PIN_HEADLIGHT     = 5;   // PWM (Timer0)
constexpr uint8_t PIN_TAIL          = 6;   // PWM (Timer0)
constexpr uint8_t PIN_TURN_RIGHT    = 7;
constexpr uint8_t PIN_SONAR_TRIG    = 8;
constexpr uint8_t PIN_ESC           = 9;
constexpr uint8_t PIN_STEER         = 10;
constexpr uint8_t PIN_REVERSE_LIGHT = 13;
constexpr uint8_t PIN_POT           = A0;
constexpr uint8_t PIN_BUZZER        = A1;  // tone() on Timer2
constexpr uint8_t PIN_LIGHT_SENSOR  = A2;  // 5V - CdS - A2 - 10k - GND: brighter = higher
constexpr uint8_t PIN_SONAR_REAR_ECHO  = 11;  // PB3; the pin-change code in sonar.cpp is fixed to D11/D12
constexpr uint8_t PIN_SONAR_FRONT_ECHO = 12;  // PB4

// ---------- Identification ----------
constexpr char SKETCH_VERSION[] PROGMEM = "2026.12.11.1";  // in the "#RC-CAR" console line

// ---------- Link to the laptop ----------
constexpr uint32_t SERIAL_BAUD       = 115200;
constexpr uint16_t LINK_TIMEOUT_MS   = 300;   // no valid frame this long -> neutral
constexpr uint16_t STATUS_PERIOD_MS  = 50;
constexpr uint16_t BOOT_NEUTRAL_MS   = 3000;  // ESC arming: neutral after power-up
// Console lines ("#" + text + CR LF) share the serial line with the status frames. One
// is printed only when the transmit buffer (63 bytes free when empty) has room for this many
// bytes, so printing never blocks. The longest line is the circuit check's
// "#sense: pot=1023 light=1023 rear=400 front=400 pulses=65535" + CR LF.
constexpr uint8_t  CONSOLE_LINE_MAX_BYTES = 61;
static_assert(sizeof(SKETCH_VERSION) - 1 + 8 + 16 + 2 <= CONSOLE_LINE_MAX_BYTES, "SKETCH_VERSION too long for a console line");

// ---------- Main loop and safety ----------
constexpr uint16_t TICK_MS           = 10;
constexpr uint16_t WIRE_TIMEOUT_US   = 3000;  // one I2C byte takes about 0.25 ms; a timeout switches the LCD off
// Backpack addresses probed at boot, in order; the first that answers is used.
constexpr uint8_t  LCD_I2C_ADDRESSES[] = {0x27, 0x3F};
constexpr uint8_t  LCD_CHARS_PER_LOOP = 1;    // about 3 ms of I2C per character
// The backpack is probed this often; after this many silent probes in a row the LCD counts as
// unplugged, and one answer afterwards starts it again (LCD_POWER_UP_MS later).
constexpr uint16_t LCD_PROBE_PERIOD_MS = 1000;
constexpr uint8_t  LCD_PROBE_MISSES    = 3;
// A backpack that answers again is started this long after: the HD44780 takes no commands for
// 40 ms after its supply comes up.
constexpr uint16_t LCD_POWER_UP_MS     = 50;
// When no backpack in the list answers at boot, the bus is scanned once over this range
// (the usable 7-bit addresses) to tell a wrong address from a missing wire.
constexpr uint8_t  I2C_SCAN_FIRST      = 0x08;
constexpr uint8_t  I2C_SCAN_LAST       = 0x77;

// ---------- Logic supply voltage ----------
// Vcc is measured by reading the internal 1.1 V bandgap against Vcc. The reference is
// +-10 % from chip to chip, so the figure shows a sag, not an exact voltage.
constexpr uint16_t BANDGAP_MV          = 1100;
constexpr uint16_t VCC_PERIOD_MS       = 5000;  // one measurement, one "#vcc:" console line
constexpr uint16_t VCC_SETTLE_US       = 2000;  // the bandgap needs this long after the ADC input is switched to it

// ---------- ESC and steering ----------
constexpr int16_t ESC_MIN_US         = 1000;
constexpr int16_t ESC_NEUTRAL_US     = 1500;
constexpr int16_t ESC_MAX_US         = 2000;
// The car's neutral range is unknown, so the thresholds err toward "the brake
// pedal sends neutral": a forward run counts only when it is surely past the
// ESC's neutral range and lasts two 20 ms servo frames; a brake counts as
// applied as soon as it may have been seen (any pulse below neutral).
constexpr uint8_t  ESC_FORWARD_SURE_PCT = 12;
constexpr uint16_t ESC_CONFIRM_MS       = 40;
constexpr int16_t STEER_CENTER_US    = 1500;  // trim here if the car does not run straight
constexpr int16_t STEER_RANGE_US     = 750;
constexpr bool    STEER_REVERSE      = true;
constexpr uint8_t STEER_DEADBAND_PCT = 2;

// ---------- Pedals and throttle ----------
constexpr uint8_t PEDAL_DEADZONE_PCT = 3;
constexpr uint8_t PEDAL_TOP_PCT      = 97;
constexpr uint8_t PEDAL_DOUBLING_PCT = 25;    // the output doubles every this much pedal travel (car.cpp pedalCurve)
constexpr uint8_t THROTTLE_RAMP_STEP = 3;     // percent per tick (0 -> 100% in 0.33 s)

// ---------- Output (percent of the full ESC range: everything the battery and motor give) ----------
// The potentiometer sets the max output from 0 to 100 % end to end; each gear may use this share of it.
constexpr uint8_t GEAR_SHARE_R_PCT   = 60;
constexpr uint8_t GEAR_SHARE_1_PCT   = 50;
constexpr uint8_t GEAR_SHARE_2_PCT   = 71;
constexpr uint8_t GEAR_SHARE_3_PCT   = 100;
constexpr uint8_t MAX_OUTPUT_STEP_PCT = 2;    // the max output moves in these steps, as fine as the status frame carries it
constexpr uint8_t POT_DEAD_LOW_PCT   = 4;     // pot travel treated as 0 / 100 at the ends
constexpr uint8_t POT_DEAD_HIGH_PCT  = 96;
constexpr uint8_t REAR_STOP_CM       = 15;    // in R, an echo this close or closer -> cap 0
// Front sonar (stage 2), forward gears: the cap falls from 100 % at FRONT_SLOW_CM to 0 at FRONT_STOP_CM.
// Inside FRONT_STOP_CM a car still closing in gets one brake pulse, then neutral until the way is clear.
constexpr uint16_t FRONT_SLOW_CM     = 250;
constexpr uint16_t FRONT_STOP_CM     = 100;
constexpr uint8_t  FRONT_CLOSING_CM  = 3;     // a reading this much nearer than the one before is closing in;
                                              // above the HC-SR04's 1 cm jitter (50 cm/s at one reading per 60 ms)
constexpr uint8_t  FRONT_BRAKE_PCT   = 100;
constexpr uint16_t FRONT_BRAKE_MS    = 500;
constexpr uint16_t RUN_WARN_S        = 8 * 60;
constexpr uint16_t RUN_STOP_S        = 10 * 60;

// ---------- Gears ----------
constexpr uint16_t SHIFT_STOP_MS     = 1500;  // neutral this long counts as stopped
constexpr uint8_t  REVERSE_ENTRY_BRAKE_PCT = 30;  // short brake, then neutral, before reverse
constexpr uint16_t REVERSE_ENTRY_BRAKE_MS  = 120;
constexpr uint16_t REVERSE_ENTRY_NEUTRAL_MS = 120;

// ---------- Lights ----------
constexpr uint8_t  HEAD_LOW_PCT      = 40;
constexpr uint8_t  HEAD_HIGH_PCT     = 100;
constexpr uint8_t  TAIL_PCT          = 20;
constexpr uint8_t  BRAKE_LIGHT_PCT   = 100;
constexpr uint8_t  BRAKE_FLASH_ABOVE_PCT = 70;  // pedal beyond this flashes the brake light
constexpr uint16_t BRAKE_FLASH_HALF_MS = 125;   // 4 Hz
constexpr uint16_t TURN_PERIOD_MS    = 667;     // 1.5 Hz
constexpr uint8_t  TURN_ON_PCT       = 30;      // wheel angle that starts a turn signal
constexpr uint8_t  TURN_OFF_PCT      = 10;      // wheel angle that ends it
constexpr uint8_t  LANE_BLINKS       = 3;
// Headlamp escort: headlights that were lit when the ignition went off stay on at the low-beam
// level for ESCORT_MS, then fade out over ESCORT_FADE_MS. Ignition on or the headlight button
// ends it at once. Headlights need the ignition otherwise.
constexpr uint16_t ESCORT_MS         = 12000;
constexpr uint16_t ESCORT_FADE_MS    = 1500;
// Emergency stop signal: after a brake beyond BRAKE_FLASH_ABOVE_PCT that stops a moving car, the
// hazard lamps come on by themselves. A pedal beyond this ends them (so does the hazard button).
constexpr uint8_t  ESS_RELEASE_ACCEL_PCT = 10;
// Auto headlights, raw light sensor reading (0..1023), smoothed; the gap is the hysteresis.
// Measured on the car: room light reads 840..945, a hand held over the sensor 690..780, so the
// shadow of a hand turns them on. A darker room reads lower: if the lights stay on there, lower
// both. With no roof hole in the cover the sensor reads dark.
constexpr uint16_t AUTO_LIGHT_ON_BELOW  = 800;
constexpr uint16_t AUTO_LIGHT_OFF_ABOVE = 850;

// ---------- Wiper ----------
constexpr uint8_t  WIPER_SWEEP_DEG   = 90;
constexpr uint16_t WIPER_SWEEP_MS    = 1200;    // one out-and-back; do not go faster
constexpr uint16_t WIPER_INTERVAL_MS = 3000;    // intermittent: start-to-start

// ---------- Buzzer ----------
constexpr uint16_t BEEP_REVERSE_PERIOD_MS = 1000;
constexpr uint16_t BEEP_REVERSE_ON_MS     = 100;
constexpr uint16_t BEEP_REVERSE_HZ        = 2000;
constexpr uint16_t BEEP_LOST_PERIOD_MS    = 250;
constexpr uint16_t BEEP_LOST_ON_MS        = 100;
constexpr uint16_t BEEP_LOST_HZ           = 2600;
constexpr uint16_t HORN_HZ                = 1000;  // steady while the horn button is held

// Melodies: the driver sign-in cues (cue frame, wheel_link.h) and ignition on and off.
// 0 Hz is a rest. The link-lost beep, the horn and the reverse beep above always win over these.
struct Note {
  uint16_t hz;
  uint16_t ms;
};
constexpr Note MELODY_WELCOME[] = {{1319, 90}, {0, 30}, {1568, 90}, {0, 30}, {2093, 180}};  // rising three notes
constexpr Note MELODY_DENIED[]  = {{2300, 120}, {0, 110}, {2300, 120}};  // failed sign-in or no driving rights
constexpr Note MELODY_LOCKED[]  = {{880, 900}};                           // too many wrong PINs
constexpr Note MELODY_GOODBYE[] = {{1568, 120}, {0, 30}, {1047, 200}};    // sign-out
constexpr Note MELODY_GREET[]   = {{1568, 100}, {0, 40}, {2093, 220}};    // a registered person was recognised
constexpr Note MELODY_IGNITION_ON[]  = {{880, 80}, {1109, 80}, {1319, 80}, {1760, 200}};  // rising A major arpeggio, no rests
constexpr Note MELODY_IGNITION_OFF[] = {{1760, 80}, {1319, 80}, {1109, 80}, {880, 220}};  // the same, falling

// ---------- Messages on the LCD ----------
constexpr uint16_t GREETING_MS = 3000;
// Two lines, centred on the 16 columns. A null line 2 shows the name carried by
// the cue frame (empty if it has none).
struct LcdMessage {
  const char* line1;
  const char* line2;
};
constexpr LcdMessage CUE_MESSAGES[CUE_COUNT] = {
    /* none    */ {"", ""},
    /* welcome */ {"WELCOME", nullptr},
    /* denied  */ {"ACCESS DENIED", nullptr},
    /* locked  */ {"PIN LOCKED", "TRY AGAIN LATER"},
    /* goodbye */ {"GOODBYE", nullptr},
    /* greet   */ {"HELLO", nullptr},
};

constexpr uint16_t READY_MS = 2000;  // shown at ignition on
constexpr LcdMessage READY_MESSAGE = {"READY", ""};

// ---------- Welcome lights (cue welcome and greet, only parked with the ignition off) ----------
constexpr uint16_t WELCOME_LIGHTS_MS        = 2000;
constexpr uint8_t  WELCOME_BLINKS           = 2;    // both turn lamps together, from the start
constexpr uint16_t WELCOME_BLINK_PERIOD_MS  = 500;
constexpr uint8_t  WELCOME_HEAD_PEAK_PCT    = 60;   // headlights fade up to this at half time, then back down

// ---------- Lamp check (ignition on) ----------
// Headlights rise to the peak, then settle to the level the headlight mode asks for.
constexpr uint8_t  LAMP_CHECK_BLINKS         = 1;    // both turn lamps together, from the start
constexpr uint16_t LAMP_CHECK_BLINK_PERIOD_MS = 500;
constexpr uint8_t  LAMP_CHECK_HEAD_PEAK_PCT  = HEAD_HIGH_PCT;
constexpr uint16_t LAMP_CHECK_FADE_UP_MS     = 1000;
constexpr uint16_t LAMP_CHECK_SETTLE_MS      = 400;

// ---------- Lock blink (cue goodbye, only in P) ----------
constexpr uint8_t  GOODBYE_BLINKS            = 1;    // both turn lamps together, from the start
constexpr uint16_t GOODBYE_BLINK_PERIOD_MS   = 500;

// ---------- Circuit check (test frame, wheel_link.h) ----------
constexpr uint16_t TEST_BUZZER_HZ        = 2000;  // steady, while the buzzer part has a level above 0
constexpr uint8_t  TEST_ESC_MAX_PCT      = 15;    // forward only; the commanded level is clamped to this
constexpr uint16_t TEST_SENSE_PERIOD_MS  = 200;   // "#sense:" console line while the check runs

// ---------- Face ----------
constexpr uint8_t  FACE_STEER_PCT       = 20;   // wheel angle that moves the pupils
constexpr uint16_t FACE_BLINK_PERIOD_MS = 4000;
constexpr uint16_t FACE_BLINK_MS        = 150;

// ---------- Sonar ----------
constexpr uint16_t SONAR_PERIOD_MS   = 60;
constexpr uint16_t SONAR_TIMEOUT_MS  = 35;      // HC-SR04 "nothing there" pulse is 38 ms
// A working HC-SR04 raises Echo within about 0.3 ms of the trigger (after its
// 8-burst, ~200 us), even with nothing in range. If the line has not risen by
// this window the sensor is not answering; 5 ms leaves wide margin and the
// check runs on the next 10 ms tick anyway.
constexpr uint16_t SONAR_START_WINDOW_MS = 5;
constexpr uint8_t  SONAR_FAULT_MISSES = 5;       // consecutive misses (about 300 ms) before the fault bit
constexpr uint16_t SONAR_MAX_CM      = 400;
static_assert(FRONT_STOP_CM < FRONT_SLOW_CM && FRONT_SLOW_CM <= SONAR_MAX_CM, "front distances out of the sonar's range");

// ---------- Wheel speed ----------
constexpr uint16_t WHEEL_MM_PER_PULSE = 220;    // one mark per turn of a 70 mm wheel; set to the real marks
constexpr uint16_t WHEEL_WINDOW_MS    = 500;
