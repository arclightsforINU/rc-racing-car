// Racing wheel serial packet receiver/echo example
// Packet: [0xAA 0x55][10-byte payload][0x55 0xAA]
// Payload: five little-endian uint16_t values
//   steering, brake, accelerator, buttons, POV

constexpr uint8_t START_MARKER[2] = {0xAA, 0x55};
constexpr uint8_t END_MARKER[2] = {0x55, 0xAA};
constexpr size_t PAYLOAD_SIZE = 10;

enum class ReceiveState : uint8_t {
  WaitForStartFirst,
  WaitForStartSecond,
  ReadPayload,
  WaitForEndFirst,
  WaitForEndSecond
};

ReceiveState receiveState = ReceiveState::WaitForStartFirst;
uint8_t payload[PAYLOAD_SIZE];
size_t payloadIndex = 0;

uint16_t steering = 0;
uint16_t brake = 0;
uint16_t accelerator = 0;
uint16_t buttons = 0;
uint16_t pov = 0xFFFF;

uint16_t readUint16LE(const uint8_t* data) {
  return static_cast<uint16_t>(data[0]) |
         (static_cast<uint16_t>(data[1]) << 8);
}

void decodePayload() {
  steering = readUint16LE(&payload[0]);
  brake = readUint16LE(&payload[2]);
  accelerator = readUint16LE(&payload[4]);
  buttons = readUint16LE(&payload[6]);
  pov = readUint16LE(&payload[8]);
}

void returnPacket() {
  // Return the valid packet unchanged to the PC.
  Serial.write(START_MARKER, 2);
  Serial.write(payload, PAYLOAD_SIZE);
  Serial.write(END_MARKER, 2);
}

bool isButtonPressed(uint8_t buttonNumber) {
  if (buttonNumber < 1 || buttonNumber > 13) {
    return false;
  }
  return (buttons & (1U << (buttonNumber - 1))) != 0;
}

void receiveByte(uint8_t value) {
  switch (receiveState) {
    case ReceiveState::WaitForStartFirst:
      if (value == START_MARKER[0]) {
        receiveState = ReceiveState::WaitForStartSecond;
      }
      break;

    case ReceiveState::WaitForStartSecond:
      if (value == START_MARKER[1]) {
        payloadIndex = 0;
        receiveState = ReceiveState::ReadPayload;
      } else if (value != START_MARKER[0]) {
        receiveState = ReceiveState::WaitForStartFirst;
      }
      break;

    case ReceiveState::ReadPayload:
      payload[payloadIndex++] = value;
      if (payloadIndex == PAYLOAD_SIZE) {
        receiveState = ReceiveState::WaitForEndFirst;
      }
      break;

    case ReceiveState::WaitForEndFirst:
      if (value == END_MARKER[0]) {
        receiveState = ReceiveState::WaitForEndSecond;
      } else if (value == START_MARKER[0]) {
        receiveState = ReceiveState::WaitForStartSecond;
      } else {
        receiveState = ReceiveState::WaitForStartFirst;
      }
      break;

    case ReceiveState::WaitForEndSecond:
      if (value == END_MARKER[1]) {
        decodePayload();
        returnPacket();
        receiveState = ReceiveState::WaitForStartFirst;
      } else if (value == START_MARKER[0]) {
        receiveState = ReceiveState::WaitForStartSecond;
      } else {
        receiveState = ReceiveState::WaitForStartFirst;
      }
      break;
  }
}

void setup() {
  // Set the PC program to the same baud rate.
  Serial.begin(115200);
}

void loop() {
  while (Serial.available() > 0) {
    receiveByte(static_cast<uint8_t>(Serial.read()));
  }

  // The decoded values are available here for Arduino logic.
  // Example:
  // digitalWrite(LED_BUILTIN, isButtonPressed(1) ? HIGH : LOW);
}
