// Tunable settings for the RC car front camera (AI-Thinker ESP32-CAM).
#pragma once

#include <stdint.h>

#include "esp_camera.h"

// --- Wi-Fi access point (the camera's own network) ---
constexpr const char *kApSsid = "RC-CAM";
constexpr const char *kApPassword = "rccar1234";  // WPA2 needs 8..63 characters
constexpr int kApChannel = 6;
constexpr int kApMaxStations = 2;
constexpr uint8_t kApIp[4] = {192, 168, 4, 1};
constexpr uint8_t kApNetmask[4] = {255, 255, 255, 0};

// --- HTTP servers (same split as Espressif's CameraWebServer) ---
constexpr uint16_t kControlPort = 80;  // /, /status, /control, /capture
constexpr uint16_t kStreamPort = 81;   // /stream

// --- Camera defaults ---
constexpr framesize_t kDefaultFrameSize = FRAMESIZE_VGA;
constexpr int kDefaultJpegQuality = 12;  // 0..63, lower is better quality
constexpr int kCameraFrameBuffers = 2;
constexpr int kCameraXclkHz = 20000000;

// Frame buffers are sized once, at init, for this frame size. /control
// refuses larger sizes, because a JPEG that does not fit its buffer is
// dropped by the camera driver and the stream would stall.
constexpr framesize_t kMaxFrameSize = FRAMESIZE_UXGA;

// Applied only when the sensor is an OV3660, which comes up flipped and
// oversaturated. Same values as Espressif's CameraWebServer. They stay
// adjustable through /control.
constexpr int kOv3660DefaultVflip = 1;
constexpr int kOv3660DefaultBrightness = 1;
constexpr int kOv3660DefaultSaturation = -2;

// --- Flash LED ---
constexpr int kLedPin = 4;
constexpr uint32_t kLedPwmFrequencyHz = 5000;
constexpr uint8_t kLedPwmResolutionBits = 8;
constexpr int kLedDefaultIntensity = 0;  // 0..255

// The flash LED is a high-power LED on a board with no heat sink and sits
// right beside the sensor. Driven near full duty it overheats within
// minutes, so the applied duty is clamped to about 25% of full scale.
// led_intensity still accepts 0..255 and reports what was requested.
constexpr int kLedMaxDuty = 64;

// --- LEDC resources ---
// The camera driver claims an LEDC channel and timer for XCLK without telling
// the Arduino LEDC allocator, which hands out channel 0 and timer 0 first.
// Parking the camera on the highest channel and timer keeps the two apart.
constexpr ledc_channel_t kCameraLedcChannel = LEDC_CHANNEL_7;
constexpr ledc_timer_t kCameraLedcTimer = LEDC_TIMER_3;
constexpr uint8_t kLedLedcChannel = 0;

// --- AI-Thinker ESP32-CAM pins ---
constexpr int kPinPwdn = 32;
constexpr int kPinReset = -1;
constexpr int kPinXclk = 0;
constexpr int kPinSiod = 26;
constexpr int kPinSioc = 27;
constexpr int kPinD7 = 35;
constexpr int kPinD6 = 34;
constexpr int kPinD5 = 39;
constexpr int kPinD4 = 36;
constexpr int kPinD3 = 21;
constexpr int kPinD2 = 19;
constexpr int kPinD1 = 18;
constexpr int kPinD0 = 5;
constexpr int kPinVsync = 25;
constexpr int kPinHref = 23;
constexpr int kPinPclk = 22;

// --- Serial ---
constexpr unsigned long kSerialBaud = 115200;
