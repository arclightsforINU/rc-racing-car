#include "camera_service.h"

#include <Arduino.h>

#include "esp_camera.h"
#include "settings.h"

static bool ready = false;
static char errorText[96] = "";

struct SensorName {
  uint16_t pid;
  const char *name;
};

static const SensorName kSensorNames[] = {
  {OV2640_PID, "OV2640"},
  {OV3660_PID, "OV3660"},
  {OV5640_PID, "OV5640"},
};

static void fail(const char *what, esp_err_t code) {
  snprintf(errorText, sizeof(errorText), "%s (0x%x %s)", what, (unsigned)code, esp_err_to_name(code));
}

static camera_config_t buildConfig() {
  camera_config_t config = {};
  config.ledc_channel = kCameraLedcChannel;
  config.ledc_timer = kCameraLedcTimer;
  config.pin_d0 = kPinD0;
  config.pin_d1 = kPinD1;
  config.pin_d2 = kPinD2;
  config.pin_d3 = kPinD3;
  config.pin_d4 = kPinD4;
  config.pin_d5 = kPinD5;
  config.pin_d6 = kPinD6;
  config.pin_d7 = kPinD7;
  config.pin_xclk = kPinXclk;
  config.pin_pclk = kPinPclk;
  config.pin_vsync = kPinVsync;
  config.pin_href = kPinHref;
  config.pin_sccb_sda = kPinSiod;
  config.pin_sccb_scl = kPinSioc;
  config.pin_pwdn = kPinPwdn;
  config.pin_reset = kPinReset;
  config.xclk_freq_hz = kCameraXclkHz;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = kMaxFrameSize;
  config.jpeg_quality = kDefaultJpegQuality;
  config.fb_count = kCameraFrameBuffers;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  // Latency over smoothness: always hand out the newest frame, drop the rest.
  config.grab_mode = CAMERA_GRAB_LATEST;
  return config;
}

static void applySensorDefaults(sensor_t *sensor) {
  if (sensor->id.PID == OV3660_PID) {
    sensor->set_vflip(sensor, kOv3660DefaultVflip);
    sensor->set_brightness(sensor, kOv3660DefaultBrightness);
    sensor->set_saturation(sensor, kOv3660DefaultSaturation);
  }
  // Buffers were sized for kMaxFrameSize at init; run at the smaller default.
  sensor->set_framesize(sensor, kDefaultFrameSize);
}

bool cameraInit() {
  if (!psramFound()) {
    snprintf(errorText, sizeof(errorText), "PSRAM not found; select the AI Thinker ESP32-CAM board");
    return false;
  }
  camera_config_t config = buildConfig();
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    fail("camera init failed", err);
    return false;
  }
  sensor_t *sensor = esp_camera_sensor_get();
  if (sensor == nullptr) {
    fail("camera sensor missing after init", ESP_FAIL);
    return false;
  }
  applySensorDefaults(sensor);
  ready = true;
  return true;
}

bool cameraReady() {
  return ready;
}

const char *cameraError() {
  return errorText;
}

const char *cameraSensorName() {
  if (!ready) {
    return "none";
  }
  uint16_t pid = esp_camera_sensor_get()->id.PID;
  for (const SensorName &entry : kSensorNames) {
    if (entry.pid == pid) {
      return entry.name;
    }
  }
  return "unknown";
}
