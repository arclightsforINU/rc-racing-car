# rc_cam

Firmware for the stage 2 front camera of the RC car: an AI-Thinker ESP32-CAM
(OV3660 sensor, OV2640 also works, PSRAM required). It runs its own Wi-Fi
access point and serves JPEG over HTTP. The HTTP API follows the
CameraWebServer example of the arduino-esp32 core, so a client written for
that example also works here. The car's control link stays Bluetooth (HC-06);
this is a separate radio.

## 한국어

2단계 카메라(AI-Thinker ESP32-CAM) 펌웨어입니다. 카메라가 자체 Wi-Fi `RC-CAM`을 열고(주소 192.168.4.1), 노트북의
RC Cockpit이 그 Wi-Fi에 붙어 영상을 받습니다. 차의 UNO와는 연결되지 않고 보조배터리로 따로 켭니다.

- 기술 스택: C++, arduino-esp32 3.3 코어, `esp_camera`, `WiFi`, HTTP 서버(Espressif CameraWebServer 예제와 같은 형식)
- 포트 80: `/`(휴대폰용 보기 페이지), `/status`(설정 JSON), `/control?var=&val=`(설정 바꾸기), `/capture`(사진 한 장)
- 포트 81: `/stream`(MJPEG 영상, 한 번에 한 곳만)
- 올리기: USB-TTL 케이블을 연결하고 IO0을 GND에 이은 채 RST를 누른 뒤 Arduino IDE에서 보드 `AI Thinker ESP32-CAM`으로
  올립니다. 자세한 순서와 배선은 아래 "Uploading"에 있습니다.
- 처음 확인은 휴대폰으로 `RC-CAM`에 연결해 <http://192.168.4.1/>을 엽니다. 노트북을 `RC-CAM`에 붙이면 그동안 인터넷이 끊깁니다.

## Network

| Item | Value |
| --- | --- |
| SSID | `RC-CAM` |
| Password | `rccar1234` (WPA2) |
| Channel | 6 (fixed) |
| Address | `192.168.4.1` |
| Clients | at most 2 |

The laptop joins this network. It has no internet access while joined.
All values are constants in `settings.h`.

## Endpoints

Port 80:

- `GET /` - small page that shows the stream (for a phone).
- `GET /status` - JSON of the sensor settings: `sensor`, `framesize`,
  `quality`, `brightness`, `contrast`, `saturation`, `hmirror`, `vflip`,
  `led_intensity`, the other fields of the example, plus `stations` and
  `rssi` (strongest connected client, dBm).
- `GET /control?var=<name>&val=<int>` - 200 on success, 500 for an unknown
  `var`, a rejected value or a sensor error, 400 for a malformed query.
- `GET /capture` - one JPEG.

Port 81:

- `GET /stream` - `multipart/x-mixed-replace` MJPEG. Boundary and part headers
  (`Content-Type`, `Content-Length`, `X-Timestamp`) are the same as in the
  example. Only one stream client is served at a time.

All responses carry `Access-Control-Allow-Origin: *`.

`var` names: `framesize`, `quality`, `brightness`, `contrast`, `saturation`,
`hmirror`, `vflip`, `led_intensity`, and the rest of the example's list
(`gainceiling`, `colorbar`, `awb`, `agc`, `aec`, `awb_gain`, `agc_gain`,
`aec_value`, `aec2`, `dcw`, `bpc`, `wpc`, `raw_gma`, `lenc`, `special_effect`,
`wb_mode`, `ae_level`).

`framesize` uses the numbering of the arduino-esp32 3.x core: QQVGA 1,
QVGA 6, CIF 8, VGA 10, SVGA 11, XGA 12, HD 13, SXGA 14, UXGA 15. Larger sizes
are refused with 500, because the frame buffers are sized for UXGA.

Defaults: VGA (640x480), quality 12 (0-63, lower is better), two frame
buffers in PSRAM, newest frame wins (`CAMERA_GRAB_LATEST`). For an OV3660,
`vflip` 1, `brightness` 1 and `saturation` -2 are applied at start.

`led_intensity` takes 0-255 (default 0) and drives the flash LED on GPIO 4.
The applied duty is clamped to 64 of 255 (about 25%) because the LED
overheats at full power; `/status` reports the requested value.

If the camera fails to initialise, the access point and both servers stay up.
`/status` then answers 200 with an `error` field, and `/`, `/control`,
`/capture` and `/stream` answer 503 with the error text as the body. The
board does not reboot.

The serial port (115200 baud) logs the access point, client connections,
stream start and stop, and camera init errors.

## Uploading

The board has no USB port. Use the project USB-TTL cable (female DuPont ends):

| Cable | ESP32-CAM |
| --- | --- |
| 5V (red) | 5V |
| GND (black) | GND |
| TX | U0R |
| RX | U0T |

1. Connect IO0 to GND with a jumper.
2. Press RST, then upload from the Arduino IDE.
3. When the upload is done, remove the IO0 jumper and press RST. The sketch
   runs.

Arduino IDE settings:

- Board: `AI Thinker ESP32-CAM` (esp32 core by Espressif, tested with 3.3.12).
- Partition Scheme: `Huge APP (3MB No OTA/1MB SPIFFS)`, the board's default.
  The program is about 1.0 MB, so `Regular 4MB with spiffs` also fits.
- Open `rc_cam/rc_cam.ino`; the other files in the folder are part of the
  sketch.

Command line equivalent:

    arduino-cli compile -b esp32:esp32:esp32cam rc_cam
    arduino-cli upload -b esp32:esp32:esp32cam -p <port> rc_cam

## In the car

In normal use only 5V and GND are connected, from the power bank through the
red and black wires of the USB-TTL cable. Leave IO0 unconnected, and the TX
and RX wires off. A weak cable or power bank can reset the board when the
radio transmits; if it reboots at random, change the cable first.
