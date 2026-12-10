// RC car front camera: AI-Thinker ESP32-CAM serving MJPEG over its own
// Wi-Fi access point. See README.md.
#include <WiFi.h>

#include "camera_server.h"
#include "camera_service.h"
#include "led_flash.h"
#include "settings.h"

static void logStationEvent(arduino_event_id_t event, arduino_event_info_t info) {
  const uint8_t *mac = (event == ARDUINO_EVENT_WIFI_AP_STACONNECTED) ? info.wifi_ap_staconnected.mac : info.wifi_ap_stadisconnected.mac;
  Serial.printf(
    "[wifi] client %s %02x:%02x:%02x:%02x:%02x:%02x (%d connected)\n", (event == ARDUINO_EVENT_WIFI_AP_STACONNECTED) ? "connected" : "disconnected", mac[0], mac[1],
    mac[2], mac[3], mac[4], mac[5], WiFi.softAPgetStationNum()
  );
}

static bool startAccessPoint() {
  WiFi.persistent(false);  // do not wear the flash by saving credentials on every boot
  WiFi.onEvent(logStationEvent, ARDUINO_EVENT_WIFI_AP_STACONNECTED);
  WiFi.onEvent(logStationEvent, ARDUINO_EVENT_WIFI_AP_STADISCONNECTED);
  WiFi.mode(WIFI_AP);
  IPAddress ip(kApIp[0], kApIp[1], kApIp[2], kApIp[3]);
  IPAddress netmask(kApNetmask[0], kApNetmask[1], kApNetmask[2], kApNetmask[3]);
  if (!WiFi.softAPConfig(ip, ip, netmask)) {
    return false;
  }
  if (!WiFi.softAP(kApSsid, kApPassword, kApChannel, 0, kApMaxStations)) {
    return false;
  }
  return true;
}

void setup() {
  Serial.begin(kSerialBaud);
  Serial.println();

  if (startAccessPoint()) {
    Serial.printf("[wifi] AP up: ssid=%s channel=%d ip=%s\n", kApSsid, kApChannel, WiFi.softAPIP().toString().c_str());
  } else {
    Serial.println("[wifi] AP failed to start");
  }

  if (cameraInit()) {
    Serial.printf("[cam] camera ready: sensor=%s\n", cameraSensorName());
  } else {
    Serial.printf("[cam] camera init error: %s\n", cameraError());
  }

  if (!ledInit()) {
    Serial.println("[led] LEDC attach failed");
  }

  startCameraServers();
}

// Everything runs in the Wi-Fi and HTTP server tasks.
void loop() {
  delay(60000);
}
