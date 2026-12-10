// Flash LED on a dedicated LEDC channel, with a duty cap (see settings.h).
#pragma once

// Attaches the LED pin to LEDC and applies kLedDefaultIntensity.
// Call after the camera driver has claimed its own LEDC channel.
bool ledInit();

// Accepts 0..255 and returns false for anything else. The requested value is
// remembered; the duty actually driven is clamped to kLedMaxDuty.
bool ledSetIntensity(int requested);

// The last requested intensity, not the clamped duty.
int ledIntensity();
