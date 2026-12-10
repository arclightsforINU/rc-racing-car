// HTTP API compatible with Espressif's CameraWebServer example.
//   port 80: GET /, /status, /control?var=<name>&val=<int>, /capture
//   port 81: GET /stream (multipart/x-mixed-replace MJPEG)
#pragma once

// Starts both servers. Works whether or not the camera initialised: without
// a camera every endpoint except /status answers 503 with the init error.
bool startCameraServers();
