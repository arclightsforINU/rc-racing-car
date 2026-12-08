#include "Arduino.h"
#include "drive.h"
#include "wheel_link.h"
#include <stdio.h>
extern uint16_t g_rear;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s (out=%d gear=%d)\n", __LINE__, #c, drive::state().output, drive::state().gear); fails++; } } while (0)
static uint32_t now = 0;
static void step(Inputs in, int ticks = 1) { for (int i = 0; i < ticks; i++) { now += 10; drive::update(in, now); in.pressed = 0; } }
static Inputs mk(int accel, int brake, uint32_t pressed = 0, bool alive = true) { Inputs in; in.linkAlive = alive; in.accel = accel; in.brake = brake; in.pressed = pressed; return in; }
int main() {
  drive::begin(0);
  step(mk(0,0), 10);
  CHECK(drive::state().gear == GEAR_P && !drive::state().ignitionOn);
CHECK(!drive::state().moving);              // boot is not movement, although the shift rules count from it
  step(mk(0,0,BTN_IGNITION));                 // no brake: refused
  CHECK(!drive::state().ignitionOn);
  step(mk(0,50,BTN_IGNITION));                // brake: starts
  CHECK(drive::state().ignitionOn);
  step(mk(0,50,BTN_PADDLE_UP), 1);            // P->1 needs stop (>=1.5 s neutral) and brake
  CHECK(drive::state().gear == GEAR_P);       // boot at ~0.11 s: not yet stopped long enough
  step(mk(0,50), 200);
  CHECK(!drive::state().moving);              // a brake from rest is not a moving car
  step(mk(0,50,BTN_PADDLE_UP));
  CHECK(drive::state().gear == GEAR_1);
  // arming: now ~2.2 s < 3 s -> throttle blocked
  step(mk(100,0), 5);
  CHECK(drive::state().output == 0);
  step(mk(0,0), 100);                         // past arming, accel released
  step(mk(100,0), 1);
  CHECK(drive::state().output == 3);          // ramp 3 per tick
  CHECK(drive::state().moving);
  step(mk(100,0), 30);
  CHECK(drive::state().output == 50);         // gear 1: half of a full max output
  CHECK(drive::state().maxOutputPct == 100 && drive::state().limit == LIMIT_GEAR);
  g_analog = 512; step(mk(100,0), 200);       // pot half way: max output 50, gear 1 half of it
  CHECK(drive::state().maxOutputPct == 50 && drive::state().output == 25 && drive::state().limit == LIMIT_POT);
  g_analog = 0; step(mk(100,0), 200);         // pot fully down: nothing goes
  CHECK(drive::state().maxOutputPct == 0 && drive::state().output == 0 && drive::state().limit == LIMIT_POT);
  g_analog = 1023; step(mk(100,0), 200);
  CHECK(drive::state().output == 50 && drive::state().maxOutputPct == 100);
  step(mk(100,0,BTN_PADDLE_UP)); step(mk(100,0,BTN_PADDLE_UP));   // 1->2->3 while on throttle, no brake needed
  CHECK(drive::state().gear == GEAR_3);
  step(mk(100,0), 30);
  CHECK(drive::state().output == 100);        // gear 3: the whole max output
  step(mk(100,0,BTN_PADDLE_DOWN)); CHECK(drive::state().output <= 71);
  step(mk(100,0,BTN_PADDLE_DOWN)); step(mk(100,0), 30);
  CHECK(drive::state().gear == GEAR_1 && drive::state().output == 50);   // cap drops at once on downshift, ramp is not needed
  // brake: first press brakes, second press is neutral
  step(mk(0,60), 5);                           // long enough for the ESC to see it
  CHECK(drive::state().output == -60 && drive::state().moving);   // braking, throttle cut a moment ago
  step(mk(0,0));
  CHECK(drive::state().output == 0);
  step(mk(0,60));
  CHECK(drive::state().output == 0);          // second press: neutral, never reverse
  step(mk(0,0), 200);
  CHECK(!drive::state().moving);              // SHIFT_STOP_MS without throttle
  // to R: needs brake + 1.5 s stop; 1->P->R
  step(mk(0,50,BTN_PADDLE_DOWN)); CHECK(drive::state().gear == GEAR_P);
  step(mk(0,50,BTN_PADDLE_DOWN)); CHECK(drive::state().gear == GEAR_R);
  step(mk(0,0), 3);
  step(mk(100,0), 1); CHECK(drive::state().output == -3);        // ESC already braked: ramped reverse at once
  step(mk(100,0), 30); CHECK(drive::state().output == -60);      // R: 60 % of the max output
  g_rear = 15; step(mk(100,0), 1); CHECK(drive::state().output == 0);   // rear within 15 cm
  g_rear = 16; step(mk(100,0), 40); CHECK(drive::state().output == -60);
  g_rear = 65535;
  
  // link loss: neutral at once, and throttle must be released before moving again
  step(mk(100,0,0,false)); CHECK(drive::state().output == 0);
  step(mk(100,0), 20); CHECK(drive::state().output == 0);
  step(mk(0,0)); step(mk(100,0), 40); CHECK(drive::state().output == -60);
  // run timer: stop at 10 min, warn at 8
  step(mk(100,0), 100*60*7 - 1000); 
  CHECK(!drive::state().timeWarn || drive::state().runSeconds >= 480);
  step(mk(100,0), 100*60*2);
  CHECK(drive::state().timeWarn && !drive::state().timeStop);
  step(mk(100,0), 100*60*1 + 3000);
  CHECK(drive::state().timeStop && drive::state().output == 0);
  printf("run time %d s\n", drive::state().runSeconds);
  printf(fails ? "FAILED\n" : "ok\n");
  return fails;
}
