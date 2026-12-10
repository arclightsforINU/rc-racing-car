// Camera driver setup and the state the HTTP handlers need.
#pragma once

// Initialises the driver and applies the defaults from settings.h.
// Returns false on failure; cameraError() then says why. Never reboots.
bool cameraInit();

bool cameraReady();

// Empty string while the camera is ready.
const char *cameraError();

// "OV3660", "OV2640", ... or "unknown"; "none" when the camera is not ready.
const char *cameraSensorName();
