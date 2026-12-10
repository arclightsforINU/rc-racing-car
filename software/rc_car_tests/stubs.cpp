#include "Arduino.h"
#include "sonar.h"
#include "wheel_speed.h"
int g_analog = 1023;
uint16_t g_rear = 65535, g_front = 65535;
bool g_frontNoEcho = false;
namespace sonar {
uint16_t distanceCm(SonarId id) { return id == SONAR_REAR ? g_rear : g_front; }
bool notAnswering(SonarId id) { return id == SONAR_FRONT && g_frontNoEcho; }
}
namespace wheel_speed { uint16_t cmPerSecond() { return 0; } uint16_t pulseCount() { return 0; } }
SerialMock Serial;
