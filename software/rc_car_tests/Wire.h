#pragma once
#include "Arduino.h"
#include <set>
// g_timeoutOnProbe: the probe call leaves the timeout flag set, as a hung bus would.
extern std::set<int> g_present; extern int g_probeLast; extern bool g_timeoutFlag, g_timeoutOnProbe;
struct TwoWire {
  void begin() {}
  void setWireTimeout(uint32_t, bool) {}
  void beginTransmission(int a) { g_probeLast = a; }
  int endTransmission() { if (g_timeoutOnProbe) g_timeoutFlag = true; return g_present.count(g_probeLast) ? 0 : 2; }
  bool getWireTimeoutFlag() { return g_timeoutFlag; }
};
extern TwoWire Wire;
