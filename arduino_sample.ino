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

// Latest values decoded from a valid serial packet.
// Copy these into user-facing variables in loop().
uint16_t receivedSteer = 0;
uint16_t receivedBrakePedal = 0;
uint16_t receivedAcceleratorPedal = 0;
uint16_t receivedButtons = 0;
uint16_t receivedPov = 0xFFFF;

uint16_t readUint16LE(const uint8_t* data) {
  return static_cast<uint16_t>(data[0]) |
         (static_cast<uint16_t>(data[1]) << 8);
}

void decodePayload() {
  receivedSteer = readUint16LE(&payload[0]);
  receivedBrakePedal = readUint16LE(&payload[2]);
  receivedAcceleratorPedal = readUint16LE(&payload[4]);
  receivedButtons = readUint16LE(&payload[6]);
  receivedPov = readUint16LE(&payload[8]);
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
  return (receivedButtons & (1U << (buttonNumber - 1))) != 0;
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

  // 16-bit wheel and pedal values from the latest valid packet.
  uint16_t steer = receivedSteer;
  uint16_t brake_pedal = receivedBrakePedal;
  uint16_t accelerator_pedal = receivedAcceleratorPedal;
  uint16_t pov = receivedPov;

  // Each button is stored separately. true means pressed.
  bool button_1 = isButtonPressed(1);
  bool button_2 = isButtonPressed(2);
  bool button_3 = isButtonPressed(3);
  bool button_4 = isButtonPressed(4);
  bool button_5 = isButtonPressed(5);
  bool button_6 = isButtonPressed(6);
  bool button_7 = isButtonPressed(7);
  bool button_8 = isButtonPressed(8);
  bool button_9 = isButtonPressed(9);
  bool button_10 = isButtonPressed(10);
  bool button_11 = isButtonPressed(11);
  bool button_12 = isButtonPressed(12);
  bool button_13 = isButtonPressed(13);

  // Add your Arduino logic below using steer, brake_pedal,
  // accelerator_pedal, pov, and button_1 through button_13.
}
