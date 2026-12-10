#pragma once
#include "Arduino.h"
// Last pulse (microseconds) and last angle (degrees) written to each pin.
inline int* servoUs() { static int v[32]; return v; }
inline int* servoDeg() { static int v[32]; return v; }
struct Servo {
  int pin = 0;
  void attach(int p, int = 0, int = 0) { pin = p; }
  void writeMicroseconds(int v) { servoUs()[pin] = v; }
  void write(int degrees) { servoDeg()[pin] = degrees; }
};
