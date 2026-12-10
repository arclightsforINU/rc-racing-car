# rc-racing-car

Code for an Arduino RC car and RC Cockpit, the laptop program that drives it from a steering wheel and shows
its dashboard. Car sketch version 2026.12.08.2. The program warns when the car runs a sketch version other
than the one it was built for, so use the sketch and the program from the same release.

## English

### Contents

| Path | Runs on | What it is |
| --- | --- | --- |
| `rc_car/` | Arduino UNO | The car sketch. Its `settings.h` is set for stage 1. |
| `rc_cam/` | AI-Thinker ESP32-CAM | Stage 2 camera firmware (Wi-Fi `RC-CAM`); see its README. |
| `rc_car_tests/` | Computer | Host tests of the car sketch against small Arduino stand-ins: `sh rc_car_tests/run.sh`. |
| `rc_car_sim/` | Computer | The world of the simulated car in RC Cockpit's demo build. |
| `WheelMonitor/` | Laptop | RC Cockpit source (Python, PySide6); see its README. Its history starts in [WCL-INU/T98F296GTB_WheelMonitor](https://github.com/WCL-INU/T98F296GTB_WheelMonitor). |
| `tools/stage_zips.py` | Computer | Writes the two car zips of a release into `dist/`. |

### Stage 1 and stage 2

Both stages run the same sketch. Stage 2 fits the front sonar (echo D12) and the TCRT5000 wheel speed
sensor (D2), and turns them on in `rc_car/settings.h`:

```cpp
constexpr bool HAS_FRONT_SONAR = true;
constexpr bool HAS_WHEEL_SPEED = true;
```

If only one of the two parts is fitted, set only that one to `true`. The HC-06 needs no code change, but its
speed must be set to 115200 before it goes in the car (`AT+BAUD8`; see "HC-06 setup" in
`WheelMonitor/README.md`).

### Release files

Each release carries these zips:

| File | What it is |
| --- | --- |
| `rc_car_stage1.zip` | `rc_car/` set for stage 1. |
| `rc_car_stage2.zip` | `rc_car/` set for stage 2, and `rc_cam/`. |
| `RCCockpit-windows.zip`, `RCCockpit-mac.zip` | RC Cockpit, built to run without Python. |
| `RCCockpitDemo-windows.zip`, `RCCockpitDemo-mac.zip` | The same program with a simulated car and the keyboard as the wheel. |

### Uploading the car sketch

1. Open `rc_car/rc_car.ino` in the Arduino IDE. The folder must keep the name `rc_car`; the other files in it
   are part of the sketch and open as tabs.
2. Install the library `LiquidCrystal I2C` by Frank de Brabander. Servo and Wire come with the IDE.
3. Board `Arduino Uno`, port of the UNO. Close RC Cockpit first, since it holds the port.
4. Stage 2: unplug the HC-06 TXD wire from D0 while uploading, and plug it back in afterwards.

The camera firmware is uploaded through the USB-TTL cable; the steps are in `rc_cam/README.md`.

### Making a release

1. Run the tests: `sh rc_car_tests/run.sh`, and RC Cockpit's tests as its README says.
2. When the car sketch changes, raise `SKETCH_VERSION` in `rc_car/settings.h` and `EXPECTED_SKETCH_VERSION`
   in `WheelMonitor/carlink/protocol.py` together; RC Cockpit's tests compare them.
3. Build the four RC Cockpit zips as `WheelMonitor/README.md` says (the Windows ones on Windows) and put them
   in `dist/`.
4. `python3 tools/stage_zips.py` writes `dist/rc_car_stage1.zip` and `dist/rc_car_stage2.zip`.
5. `gh release create <version> dist/*.zip --title <version>`, where `<version>` is the sketch version.

`dist/` is not in git.

### Checked for this release

- The sketch compiles for the Arduino UNO (arduino:avr 1.8.8). Stage 1: 23,910 bytes of program storage
  (74 %) and 1,431 bytes of RAM (69 %). Stage 2: 24,220 bytes (75 %) and 1,437 bytes (70 %).
- `rc_cam` compiles for the ESP32-CAM (esp32 core 3.3.12, Huge APP): 1,026,445 bytes (32 %).
- `rc_car_tests` passes with the stage 1 and the stage 2 settings.
- RC Cockpit's tests pass: 876 tests.
- None of this was run on the real car.

## 한국어

- `rc_car`: 차 스케치입니다. `settings.h`는 1단계 설정입니다.
- 2단계도 같은 스케치를 씁니다. 앞 초음파와 바퀴 속도 센서를 단 뒤 `settings.h`의 `HAS_FRONT_SONAR`, `HAS_WHEEL_SPEED` 두 줄을 `true`로 바꿉니다. 둘 중 하나만 달았으면 단 것만 `true`로 둡니다.
- `rc_cam`: 2단계 ESP32-CAM 카메라 프로그램입니다. 올리는 방법은 그 폴더의 README에 있습니다.
- `rc_car_tests`, `rc_car_sim`: 차 스케치를 컴퓨터에서 시험하는 코드와, 데모 프로그램 속 가상의 차입니다.
- `WheelMonitor`: 노트북 프로그램 RC Cockpit의 소스입니다.
- Releases에 바로 쓸 수 있는 zip이 있습니다. `rc_car_stage1.zip`은 1단계 설정의 스케치이고, `rc_car_stage2.zip`은 2단계 설정의 스케치와 카메라 프로그램입니다. `RCCockpit-windows.zip`, `RCCockpit-mac.zip`은 파이썬 없이 실행되는 프로그램이고, `RCCockpitDemo-*`는 가상의 차와 키보드로 동작하는 연습용입니다.
- HC-06은 코드를 바꿀 필요가 없습니다. 차에 달기 전에 `AT+BAUD8`로 속도를 115200으로 바꿉니다.
- 차 스케치는 Arduino IDE에서 `rc_car/rc_car.ino`를 열어 올립니다. 폴더 이름은 `rc_car`로 둡니다. 라이브러리는 LiquidCrystal I2C(Frank de Brabander)를 설치하고, 보드는 Arduino Uno를 고릅니다. 2단계는 올리는 동안 D0의 HC-06 TXD 선을 뺍니다.
- 프로그램은 차의 스케치 버전이 자기와 맞지 않으면 경고합니다. 같은 릴리스의 스케치와 프로그램을 같이 씁니다.
- 고친 코드는 `git commit` 후 `git push`로 올립니다. 릴리스 zip을 새로 만드는 순서는 영어 본문의 "Making a release"에 있습니다. 차 코드 zip 두 개는 `python3 tools/stage_zips.py`가 `dist/`에 만듭니다.
