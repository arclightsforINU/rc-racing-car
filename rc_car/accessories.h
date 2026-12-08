// Lights, wiper, buzzer and the driver face selection. Nothing here touches the
// ESC; it only reads the driver input and the drive state. While the circuit check runs
// (in.test.active) every output but the commanded part is at rest.
#pragma once
#include "car_types.h"
#include "face.h"

namespace accessories {

void begin(uint32_t now);
void update(const Inputs& in, const DriveState& drive, uint32_t now);
const AccessoryState& state();

}  // namespace accessories
