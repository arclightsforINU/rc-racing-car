#include "led_flash.h"

#include <Arduino.h>

#include "settings.h"

static int requestedIntensity = 0;

bool ledInit() {
  if (!ledcAttachChannel(kLedPin, kLedPwmFrequencyHz, kLedPwmResolutionBits, kLedLedcChannel)) {
    return false;
  }
  return ledSetIntensity(kLedDefaultIntensity);
}

bool ledSetIntensity(int requested) {
  if (requested < 0 || requested > 255) {
    return false;
  }
  requestedIntensity = requested;
  return ledcWrite(kLedPin, min(requested, kLedMaxDuty));
}

int ledIntensity() {
  return requestedIntensity;
}
