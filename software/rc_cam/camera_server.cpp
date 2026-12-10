#include "camera_server.h"

#include <Arduino.h>

#include "camera_service.h"
#include "esp_camera.h"
#include "esp_http_server.h"
#include "esp_wifi.h"
#include "led_flash.h"
#include "lwip/sockets.h"
#include "settings.h"

// The boundary and part headers match the CameraWebServer example byte for
// byte so existing MJPEG clients keep working.
#define PART_BOUNDARY "123456789000000000000987654321"
static const char *kStreamContentType = "multipart/x-mixed-replace;boundary=" PART_BOUNDARY;
static const char *kStreamPart =
  "\r\n--" PART_BOUNDARY "\r\n"
  "Content-Type: image/jpeg\r\nContent-Length: %u\r\nX-Timestamp: %lu.%06lu\r\n\r\n";

static const char *kStatusBadRequest = "400 Bad Request";
static const char *kStatusServerError = "500 Internal Server Error";
static const char *kStatusUnavailable = "503 Service Unavailable";

// --- Response helpers ---

static void addCors(httpd_req_t *req) {
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
}

static esp_err_t sendError(httpd_req_t *req, const char *status, const char *message) {
  addCors(req);
  httpd_resp_set_status(req, status);
  httpd_resp_set_type(req, "text/plain");
  return httpd_resp_send(req, message, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t sendUnavailable(httpd_req_t *req) {
  return sendError(req, kStatusUnavailable, cameraError());
}

static void formatTimestamp(char *out, size_t size, const camera_fb_t *fb) {
  snprintf(out, size, "%lu.%06lu", (unsigned long)fb->timestamp.tv_sec, (unsigned long)fb->timestamp.tv_usec);
}

// --- /control ---

struct ControlVar {
  const char *name;
  int (*apply)(sensor_t *sensor, int value);
};

static int setFrameSize(sensor_t *sensor, int value) {
  if (value < 0 || value > kMaxFrameSize) {
    return -1;
  }
  return sensor->set_framesize(sensor, (framesize_t)value);
}

static int setLedIntensity(sensor_t *, int value) {
  return ledSetIntensity(value) ? 0 : -1;
}

// Same variable names as the CameraWebServer example.
static const ControlVar kControls[] = {
  {"framesize", setFrameSize},
  {"quality", [](sensor_t *s, int v) { return s->set_quality(s, v); }},
  {"contrast", [](sensor_t *s, int v) { return s->set_contrast(s, v); }},
  {"brightness", [](sensor_t *s, int v) { return s->set_brightness(s, v); }},
  {"saturation", [](sensor_t *s, int v) { return s->set_saturation(s, v); }},
  {"gainceiling", [](sensor_t *s, int v) { return s->set_gainceiling(s, (gainceiling_t)v); }},
  {"colorbar", [](sensor_t *s, int v) { return s->set_colorbar(s, v); }},
  {"awb", [](sensor_t *s, int v) { return s->set_whitebal(s, v); }},
  {"agc", [](sensor_t *s, int v) { return s->set_gain_ctrl(s, v); }},
  {"aec", [](sensor_t *s, int v) { return s->set_exposure_ctrl(s, v); }},
  {"hmirror", [](sensor_t *s, int v) { return s->set_hmirror(s, v); }},
  {"vflip", [](sensor_t *s, int v) { return s->set_vflip(s, v); }},
  {"awb_gain", [](sensor_t *s, int v) { return s->set_awb_gain(s, v); }},
  {"agc_gain", [](sensor_t *s, int v) { return s->set_agc_gain(s, v); }},
  {"aec_value", [](sensor_t *s, int v) { return s->set_aec_value(s, v); }},
  {"aec2", [](sensor_t *s, int v) { return s->set_aec2(s, v); }},
  {"dcw", [](sensor_t *s, int v) { return s->set_dcw(s, v); }},
  {"bpc", [](sensor_t *s, int v) { return s->set_bpc(s, v); }},
  {"wpc", [](sensor_t *s, int v) { return s->set_wpc(s, v); }},
  {"raw_gma", [](sensor_t *s, int v) { return s->set_raw_gma(s, v); }},
  {"lenc", [](sensor_t *s, int v) { return s->set_lenc(s, v); }},
  {"special_effect", [](sensor_t *s, int v) { return s->set_special_effect(s, v); }},
  {"wb_mode", [](sensor_t *s, int v) { return s->set_wb_mode(s, v); }},
  {"ae_level", [](sensor_t *s, int v) { return s->set_ae_level(s, v); }},
  {"led_intensity", setLedIntensity},
};

static const ControlVar *findControl(const char *name) {
  for (const ControlVar &control : kControls) {
    if (strcmp(control.name, name) == 0) {
      return &control;
    }
  }
  return nullptr;
}

static bool parseControlQuery(httpd_req_t *req, char *name, size_t nameSize, int *value) {
  char query[256];  // room for cache-busting parameters added by clients
  char valueText[16];
  if (httpd_req_get_url_query_str(req, query, sizeof(query)) != ESP_OK) {
    return false;
  }
  if (httpd_query_key_value(query, "var", name, nameSize) != ESP_OK) {
    return false;
  }
  if (httpd_query_key_value(query, "val", valueText, sizeof(valueText)) != ESP_OK) {
    return false;
  }
  char *end = nullptr;
  long parsed = strtol(valueText, &end, 10);
  if (end == valueText || *end != '\0') {
    return false;
  }
  *value = (int)parsed;
  return true;
}

static esp_err_t controlHandler(httpd_req_t *req) {
  if (!cameraReady()) {
    return sendUnavailable(req);
  }
  char name[32];
  int value = 0;
  if (!parseControlQuery(req, name, sizeof(name), &value)) {
    return sendError(req, kStatusBadRequest, "expected /control?var=<name>&val=<int>");
  }
  const ControlVar *control = findControl(name);
  if (control == nullptr) {
    return sendError(req, kStatusServerError, "unknown var");
  }
  if (control->apply(esp_camera_sensor_get(), value) < 0) {
    return sendError(req, kStatusServerError, "value rejected");
  }
  Serial.printf("[cam] %s = %d\n", name, value);
  addCors(req);
  return httpd_resp_send(req, nullptr, 0);
}

// --- /status ---

// RSSI of the strongest connected station, 0 when none is connected.
static int strongestStationRssi(int *stationCount) {
  wifi_sta_list_t list = {};
  int best = -127;
  if (esp_wifi_ap_get_sta_list(&list) != ESP_OK || list.num == 0) {
    *stationCount = 0;
    return 0;
  }
  for (int i = 0; i < list.num; i++) {
    best = max(best, (int)list.sta[i].rssi);
  }
  *stationCount = list.num;
  return best;
}

static esp_err_t sendJson(httpd_req_t *req, const char *json, int length, int capacity) {
  if (length < 0 || length >= capacity) {
    return sendError(req, kStatusServerError, "status too large");
  }
  httpd_resp_set_type(req, "application/json");
  addCors(req);
  return httpd_resp_send(req, json, length);
}

static esp_err_t statusHandler(httpd_req_t *req) {
  char json[768];
  int stations = 0;
  int rssi = strongestStationRssi(&stations);

  if (!cameraReady()) {
    int length = snprintf(json, sizeof(json), "{\"error\":\"%s\",\"sensor\":\"none\",\"stations\":%d,\"rssi\":%d}", cameraError(), stations, rssi);
    return sendJson(req, json, length, sizeof(json));
  }

  const camera_status_t &st = esp_camera_sensor_get()->status;
  int length = snprintf(
    json, sizeof(json),
    "{\"sensor\":\"%s\",\"xclk\":%d,\"pixformat\":%d,\"framesize\":%d,\"quality\":%d,"
    "\"brightness\":%d,\"contrast\":%d,\"saturation\":%d,\"sharpness\":%d,"
    "\"special_effect\":%d,\"wb_mode\":%d,\"awb\":%d,\"awb_gain\":%d,"
    "\"aec\":%d,\"aec2\":%d,\"ae_level\":%d,\"aec_value\":%d,"
    "\"agc\":%d,\"agc_gain\":%d,\"gainceiling\":%d,\"bpc\":%d,\"wpc\":%d,"
    "\"raw_gma\":%d,\"lenc\":%d,\"hmirror\":%d,\"vflip\":%d,\"dcw\":%d,\"colorbar\":%d,"
    "\"led_intensity\":%d,\"stations\":%d,\"rssi\":%d}",
    cameraSensorName(), kCameraXclkHz / 1000000, (int)esp_camera_sensor_get()->pixformat, (int)st.framesize, (int)st.quality,
    (int)st.brightness, (int)st.contrast, (int)st.saturation, (int)st.sharpness,
    (int)st.special_effect, (int)st.wb_mode, (int)st.awb, (int)st.awb_gain,
    (int)st.aec, (int)st.aec2, (int)st.ae_level, (int)st.aec_value,
    (int)st.agc, (int)st.agc_gain, (int)st.gainceiling, (int)st.bpc, (int)st.wpc,
    (int)st.raw_gma, (int)st.lenc, (int)st.hmirror, (int)st.vflip, (int)st.dcw, (int)st.colorbar,
    ledIntensity(), stations, rssi
  );
  return sendJson(req, json, length, sizeof(json));
}

// --- /capture ---

// The LED stays at the level set through led_intensity; unlike the example it
// is not pulsed around each capture.
static esp_err_t captureHandler(httpd_req_t *req) {
  if (!cameraReady()) {
    return sendUnavailable(req);
  }
  camera_fb_t *fb = esp_camera_fb_get();
  if (fb == nullptr) {
    Serial.println("[cam] capture failed");
    return sendError(req, kStatusServerError, "capture failed");
  }
  char timestamp[32];
  formatTimestamp(timestamp, sizeof(timestamp), fb);
  httpd_resp_set_type(req, "image/jpeg");
  httpd_resp_set_hdr(req, "Content-Disposition", "inline; filename=capture.jpg");
  httpd_resp_set_hdr(req, "X-Timestamp", timestamp);
  addCors(req);
  esp_err_t res = httpd_resp_send(req, (const char *)fb->buf, fb->len);
  esp_camera_fb_return(fb);
  return res;
}

// --- / ---

static esp_err_t indexHandler(httpd_req_t *req) {
  if (!cameraReady()) {
    return sendUnavailable(req);
  }
  char page[512];
  int length = snprintf(
    page, sizeof(page),
    "<!DOCTYPE html><html><head><meta charset=\"utf-8\">"
    "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
    "<title>RC-CAM</title><style>body{margin:0;background:#000}img{width:100%%;display:block}</style></head>"
    "<body><img id=\"v\" alt=\"stream\">"
    "<script>document.getElementById('v').src='http://'+location.hostname+':%u/stream';</script>"
    "</body></html>",
    (unsigned)kStreamPort
  );
  httpd_resp_set_type(req, "text/html");
  addCors(req);
  return httpd_resp_send(req, page, length);
}

// --- /stream (port 81) ---

static void describePeer(httpd_req_t *req, char *out, size_t size) {
  sockaddr_in peer = {};
  socklen_t peerSize = sizeof(peer);
  snprintf(out, size, "?");
  if (getpeername(httpd_req_to_sockfd(req), (sockaddr *)&peer, &peerSize) != 0) {
    return;
  }
  inet_ntop(AF_INET, &peer.sin_addr, out, size);
}

// Each frame goes out as small writes; without TCP_NODELAY the second one can
// wait for the client's delayed ACK, which adds tens of milliseconds.
static void disableNagle(httpd_req_t *req) {
  int enable = 1;
  setsockopt(httpd_req_to_sockfd(req), IPPROTO_TCP, TCP_NODELAY, &enable, sizeof(enable));
}

static esp_err_t sendStreamFrame(httpd_req_t *req) {
  camera_fb_t *fb = esp_camera_fb_get();
  if (fb == nullptr) {
    Serial.println("[cam] stream capture failed");
    return ESP_FAIL;
  }
  char partHeader[160];
  int headerLength = snprintf(
    partHeader, sizeof(partHeader), kStreamPart, (unsigned)fb->len, (unsigned long)fb->timestamp.tv_sec, (unsigned long)fb->timestamp.tv_usec
  );
  esp_err_t res = httpd_resp_send_chunk(req, partHeader, headerLength);
  if (res == ESP_OK) {
    res = httpd_resp_send_chunk(req, (const char *)fb->buf, fb->len);
  }
  esp_camera_fb_return(fb);
  return res;
}

static esp_err_t streamHandler(httpd_req_t *req) {
  if (!cameraReady()) {
    return sendUnavailable(req);
  }
  httpd_resp_set_type(req, kStreamContentType);
  addCors(req);
  disableNagle(req);

  char peer[INET_ADDRSTRLEN];
  describePeer(req, peer, sizeof(peer));
  Serial.printf("[cam] stream started for %s\n", peer);

  uint32_t frames = 0;
  int64_t startUs = esp_timer_get_time();
  esp_err_t res = ESP_OK;
  while ((res = sendStreamFrame(req)) == ESP_OK) {
    frames++;
  }
  Serial.printf("[cam] stream stopped for %s after %lu frames in %.1f s\n", peer, (unsigned long)frames, (esp_timer_get_time() - startUs) / 1e6);
  // A non-OK return makes the server close the socket, which ends the
  // never-terminated chunked response.
  return res;
}

// --- Server startup ---

static const httpd_uri_t kControlUris[] = {
  {"/", HTTP_GET, indexHandler, nullptr},
  {"/status", HTTP_GET, statusHandler, nullptr},
  {"/control", HTTP_GET, controlHandler, nullptr},
  {"/capture", HTTP_GET, captureHandler, nullptr},
};

static const httpd_uri_t kStreamUris[] = {
  {"/stream", HTTP_GET, streamHandler, nullptr},
};

// Each server owns a UDP control socket for its own shutdown signalling;
// the two must not share a port.
constexpr uint16_t kControlCtrlPort = 32768;
constexpr uint16_t kStreamCtrlPort = 32769;

template<size_t N>
static bool startServer(uint16_t port, uint16_t ctrlPort, const httpd_uri_t (&uris)[N]) {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = port;
  config.ctrl_port = ctrlPort;
  httpd_handle_t handle = nullptr;
  if (httpd_start(&handle, &config) != ESP_OK) {
    Serial.printf("[cam] HTTP server on port %u failed to start\n", (unsigned)port);
    return false;
  }
  for (const httpd_uri_t &uri : uris) {
    httpd_register_uri_handler(handle, &uri);
  }
  Serial.printf("[cam] HTTP server on port %u ready\n", (unsigned)port);
  return true;
}

bool startCameraServers() {
  bool controlUp = startServer(kControlPort, kControlCtrlPort, kControlUris);
  bool streamUp = startServer(kStreamPort, kStreamCtrlPort, kStreamUris);
  return controlUp && streamUp;
}
