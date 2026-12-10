// The car on a computer: software/rc_car (car.cpp and every module it uses) compiled against the
// Arduino stand-ins in software/rc_car_tests, in a small world. The RC Cockpit demo build starts
// it and talks to it as it would to the UNO over the USB cable.
//
// stdin carries packets: kind (1 byte), length (1 byte), payload.
//   kind 0: bytes the laptop sent on the serial line.
//   kind 1: an environment change, ASCII "<name> <value>":
//           pot 0..1023, light 0..1023, rear_by <cm> (moves the obstacle behind the car).
// stdout carries what the car writes on its serial line, unframed. The program ends when stdin closes.
//
// Build: python tools/build_car_sim.py (in software/WheelMonitor).

#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <mutex>
#include <set>
#include <string>
#include <thread>
#include <vector>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#include <windows.h>
#define read_stdin(buffer, size) _read(0, buffer, size)
#else
#include <unistd.h>
#define read_stdin(buffer, size) read(0, buffer, size)
#endif

#include "Arduino.h"
#include "LiquidCrystal_I2C.h"
#include "Servo.h"
#include "Wire.h"
#include "car.h"
#include "settings.h"

// ---------- what the stand-ins expect a test (here: the world) to define ----------

SerialMock Serial;
int g_analog = 1023;
uint32_t g_micros = 0, g_millis = 0;
volatile uint8_t PINB, PCMSK0, PCICR, PCIFR;
std::set<int> g_present{0x27};
int g_probeLast;
TwoWire Wire;
int g_lcdAddr = 0, g_lcdWrites = 0, g_flagAfterWrites = 0;
bool g_timeoutFlag = false, g_timeoutOnProbe = false;
char g_screen[2][17];

namespace {

// ---------- the world ----------

constexpr float TOP_SPEED_CM_S = 400;   // full forward ESC command, wheels on the ground
constexpr float RESPONSE_S = 0.6f;      // time constant of the speed following the ESC
constexpr float BUMPER_CM = 3;          // the rear sonar cannot get closer than this
constexpr float START_REAR_CM = 80;     // obstacle behind the car at power-on
constexpr float FAR_REAR_CM = SONAR_MAX_CM + 100;  // the obstacle follows beyond this
constexpr uint16_t SUPPLY_MV = 4950;    // USB supply as the UNO's bandgap measurement sees it
constexpr int DAY_LIGHT = 900;          // light sensor reading in room light (auto lights switch at 800 / 850)

// HC-SR04: the echo line rises about 460 us after the trigger pulse and stays high 58 us per cm,
// or about 38 ms when nothing is in range.
constexpr uint32_t ECHO_DELAY_US = 460;
constexpr uint32_t US_PER_CM = 58;
constexpr uint32_t NOTHING_THERE_US = 38000;

struct World {
  float speedCmS = 0;
  float rearCm = START_REAR_CM;

  void step(float dt) {
    int us = servoUs()[PIN_ESC];
    float throttle = us == 0 ? 0 : static_cast<float>(us - ESC_NEUTRAL_US) / (ESC_MAX_US - ESC_NEUTRAL_US);
    float target = constrain(throttle, -1.0f, 1.0f) * TOP_SPEED_CM_S;
    speedCmS += (target - speedCmS) * min(1.0f, dt / RESPONSE_S);
    moveRear(speedCmS * dt);
  }

  void moveRear(float cm) {
    rearCm = constrain(rearCm + cm, BUMPER_CM, FAR_REAR_CM);
    if (rearCm == BUMPER_CM && speedCmS < 0) speedCmS = 0;
  }
};

struct Edge {
  uint32_t atUs;
  uint8_t mask;
  bool high;
};

// The echo of each trigger pulse, as edges on the armed channel's pin of port B.
struct Echoes {
  uint32_t triggersSeen = 0;
  std::deque<Edge> pending;

  void watch(const World& world, uint32_t nowUs) {
    uint32_t triggers = pinRises()[PIN_SONAR_TRIG];
    if (triggers == triggersSeen) return;
    triggersSeen = triggers;
    uint8_t mask = PCMSK0;
    if (mask == 0) return;
    bool rear = mask == _BV(PB3);
    float cm = rear ? world.rearCm : SONAR_MAX_CM + 1;
    uint32_t width = cm > SONAR_MAX_CM ? NOTHING_THERE_US : static_cast<uint32_t>(cm * US_PER_CM);
    pending.push_back({nowUs + ECHO_DELAY_US, mask, true});
    pending.push_back({nowUs + ECHO_DELAY_US + width, mask, false});
  }

  // Due edges reach the pin-change handler with micros() at the edge's own time.
  void deliver(uint32_t nowUs) {
    while (!pending.empty() && static_cast<int32_t>(nowUs - pending.front().atUs) >= 0) {
      Edge e = pending.front();
      pending.pop_front();
      g_micros = e.atUs;
      PINB = e.high ? (PINB | e.mask) : (PINB & ~e.mask);
      if (PCMSK0 & e.mask) PCINT0_vect();
    }
    g_micros = nowUs;
  }
};

// ---------- stdin ----------

struct Inbox {
  std::mutex lock;
  std::vector<uint8_t> serial;
  std::vector<std::string> environment;
  std::atomic<bool> closed{false};
};

void readStdin(Inbox* inbox) {
  std::vector<uint8_t> buffer;
  uint8_t chunk[512];
  for (;;) {
    int n = read_stdin(chunk, sizeof chunk);
    if (n <= 0) break;
    buffer.insert(buffer.end(), chunk, chunk + n);
    size_t at = 0;
    while (buffer.size() - at >= 2 && buffer.size() - at >= 2u + buffer[at + 1]) {
      uint8_t kind = buffer[at], length = buffer[at + 1];
      const uint8_t* payload = &buffer[at + 2];
      {
        std::lock_guard<std::mutex> guard(inbox->lock);
        if (kind == 0) inbox->serial.insert(inbox->serial.end(), payload, payload + length);
        if (kind == 1) inbox->environment.emplace_back(reinterpret_cast<const char*>(payload), length);
      }
      at += 2u + length;
    }
    buffer.erase(buffer.begin(), buffer.begin() + at);
  }
  inbox->closed = true;
}

void applyEnvironment(const std::string& line, World& world) {
  char name[16];
  float value;
  if (sscanf(line.c_str(), "%15s %f", name, &value) != 2) return;
  std::string key(name);
  if (key == "pot") pinReading(PIN_POT) = constrain(static_cast<int>(value), 0, 1023);
  if (key == "light") pinReading(PIN_LIGHT_SENSOR) = constrain(static_cast<int>(value), 0, 1023);
  if (key == "rear_by") world.moveRear(value);
}

void supplyReading() { adcResult() = static_cast<uint16_t>(static_cast<uint32_t>(BANDGAP_MV) * 1023 / SUPPLY_MV); }

}  // namespace

int main() {
#ifdef _WIN32
  _setmode(_fileno(stdin), _O_BINARY);
  _setmode(_fileno(stdout), _O_BINARY);
  timeBeginPeriod(1);  // 1 ms sleeps, so the 10 ms control step keeps its pace
#endif
  Inbox inbox;
  std::thread(readStdin, &inbox).detach();
  World world;
  Echoes echoes;
  pinReading(PIN_LIGHT_SENSOR) = DAY_LIGHT;
  adcHook() = supplyReading;

  auto start = std::chrono::steady_clock::now();
  auto elapsedUs = [&] {
    return static_cast<uint32_t>(
        std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - start).count());
  };
  car::begin(_BV(PORF));
  uint32_t lastUs = elapsedUs();

  while (!inbox.closed) {
    uint32_t nowUs = elapsedUs();
    g_millis = nowUs / 1000;
    {
      std::lock_guard<std::mutex> guard(inbox.lock);
      Serial.rx.insert(Serial.rx.end(), inbox.serial.begin(), inbox.serial.end());
      inbox.serial.clear();
      for (const std::string& line : inbox.environment) applyEnvironment(line, world);
      inbox.environment.clear();
    }
    echoes.deliver(nowUs);
    world.step((nowUs - lastUs) / 1e6f);
    lastUs = nowUs;

    car::service();

    echoes.watch(world, nowUs);
    if (!Serial.tx.empty()) {
      fwrite(Serial.tx.data(), 1, Serial.tx.size(), stdout);
      fflush(stdout);
      Serial.tx.clear();
    }
    toneLog().clear();
    std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }
  return 0;
}
