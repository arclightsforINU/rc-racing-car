# Thrustmaster T98 Ferrari 296 GTB Wheel Monitor

![WheelMonitor application screenshot / WheelMonitor 프로그램 화면](sampleImage.png)

## English

This Windows application reads steering, pedal, button, and D-pad inputs from a Thrustmaster T98 Ferrari 296 GTB racing wheel and sends them to an Arduino over a serial connection.

### Features

- Automatic or manual Windows game-controller selection
- Live steering raw value and angle display
- Live brake and accelerator raw/inverted values
- Button 1–13 state display
- Eight-direction D-pad display with raw value and angle
- Serial-port discovery and selection
- Configurable baud rate and transmission interval
- Live transmitted and returned packet values and hexadecimal data
- Korean and English interface

### Supported environment

- Thrustmaster T98 Ferrari 296 GTB (PS4/PS5/PC)
- Windows 10/11
- macOS (Qt/PySide6 build using direct IOKit input with pygame/SDL fallback)

Windows may report the wheel as `Microsoft PC-joystick driver`. If the T98 is the only connected game controller, select that device.

### Important: switch the T98 to Windows/PC mode

The T98 must be in PC mode before this application can read it correctly. Confirm that the mode LED on the wheel is **green**.

To switch to PC mode:

1. Completely close any running game.
2. Press and hold the wheel's `MODE` button for approximately five seconds.
3. When the LED flashes, keep holding `MODE` and select the green PC mode with the D-pad.
4. Release the `MODE` button.
5. Disconnect the wheel's USB cable and reconnect it.
6. Confirm that the mode LED is green.

The selected mode is stored in the wheel's internal memory.

### Running the application

Run the standalone executable without installing Python:

```text
windows/WheelMonitor.exe
```

If Windows SmartScreen appears, select `More info`, then `Run anyway`. This warning can appear because this personal build is not code-signed.

To run the Python source instead:

```powershell
py -m pip install pyserial
py windows/wheel_monitor.py
```

You can also start it with `windows/run_wheel_monitor.bat`.

### Running on macOS

The ready-to-distribute macOS build is provided as:

```text
mac/WheelMonitorMac.app.zip
```

Extract the archive and launch `WheelMonitorMac.app`. If macOS blocks the first launch, open it with Control-click → `Open`. Depending on the connection method, macOS may request Input Monitoring, Bluetooth, or USB/HID permission.

To run the source version:

```zsh
cd mac
python3 -m pip install -r requirements.txt
python3 wheel_monitor_mac_qt.py
```

You can also double-click `mac/run_wheel_monitor.command`. To rebuild the app, run `./build_mac_app.command` inside the `mac` directory. The macOS version reads the T98 directly through IOKit, uses pygame/SDL as a fallback, and uses the same 14-byte serial protocol and Arduino sketch as the Windows version.

### Usage

1. Connect the T98 and confirm that its LED is green.
2. Start `WheelMonitor.exe`.
3. Choose automatic or manual HID game-controller selection.
4. Connect the Arduino over USB.
5. Press `Refresh` in the Arduino Serial panel.
6. Select the Arduino COM port.
7. Set the same baud rate used by the Arduino sketch. The default is `115200`.
8. Set the transmission interval. The default is `20 ms`.
9. Press `Connect`.

### Serial packet format

Every frame is 14 bytes:

```text
[AA 55][10-byte payload][55 AA]
```

The payload contains five little-endian `uint16_t` values.

| Byte position | Value | Description |
|---|---|---|
| 0–1 | Start marker | `AA 55` |
| 2–3 | Steering | `0–65535` |
| 4–5 | Brake | Inverted `0–65535` |
| 6–7 | Accelerator | Inverted `0–65535` |
| 8–9 | Buttons | Button 1–13 bitmask |
| 10–11 | D-pad | Angle × 100; centered is `65535` |
| 12–13 | End marker | `55 AA` |

In the button bitmask, bit 0 represents button 1 and bit 12 represents button 13. D-pad cardinal values are up `0`, right `9000`, down `18000`, left `27000`, and centered `65535`.

### Arduino example

Upload `arduino_sample.ino` using the Arduino IDE. The sketch locates the start marker, reads and decodes the payload, verifies the end marker, and returns the valid frame to the PC.

Close the Arduino IDE Serial Monitor before connecting from WheelMonitor. A COM port cannot normally be opened by both applications simultaneously.

### Files

```text
README.md                         English and Korean documentation
sampleImage.png                   Application screenshot
arduino_sample.ino                Arduino receiver and echo example
windows/wheel_monitor.py          Windows wheel monitor and serial transmitter
windows/run_wheel_monitor.bat     Python launcher
windows/WheelMonitor.exe          Standalone Windows executable
mac/wheel_monitor_mac_qt.py       macOS Qt/PySide6 application source
mac/macos_hid.py                  Direct macOS IOKit controller backend
mac/pyinstaller_no_lipo.py        Xcode-license-free packaging helper
mac/run_wheel_monitor.command     macOS source launcher
mac/build_mac_app.command         macOS application build script
mac/WheelMonitorMac.app.zip       Packaged macOS application
```

### Notes

- Refresh the relevant device list after connecting a wheel or Arduino.
- The application and Arduino must use the same baud rate.
- The dial is an internal three-position steering-profile selector and is not exposed as a separate game input.
- The MODE button configures compatibility mode and is not exposed as a normal game button.

---

## 한국어

Thrustmaster T98 Ferrari 296 GTB 레이싱 휠을 Windows PC에 연결하여 조향, 페달, 버튼, 방향 패드 입력을 실시간으로 확인하고 해당 값을 아두이노로 전송하는 프로그램입니다.

## 주요 기능

- 연결된 Windows 게임 컨트롤러 자동 또는 수동 선택
- 스티어링 원본값과 조향 각도 표시
- 브레이크와 엑셀 원본값 및 반전된 페달값 표시
- 버튼 1~13 입력 상태 표시
- 방향 패드의 8방향, 원본값, 각도 표시
- 연결된 시리얼 포트 검색 및 선택
- Baudrate와 전송 주기 설정
- 휠 입력값을 아두이노로 실시간 전송
- 송신 및 수신 패킷의 값과 HEX 데이터 표시

## 지원 장치

- Thrustmaster T98 Ferrari 296 GTB (PS4/PS5/PC)
- Windows 10/11
- macOS (Qt/PySide6 화면, IOKit 직접 입력 및 pygame/SDL 대체 입력)

프로그램은 Windows 게임 컨트롤러 API를 사용합니다. Windows에서 장치 이름이 `Microsoft PC-joystick driver`처럼 일반적인 이름으로 표시될 수 있지만, T98만 연결되어 있다면 해당 장치를 선택하면 됩니다.

## 중요: T98을 Windows 모드로 설정하기

T98이 Windows용 PC 모드로 설정되어 있어야 프로그램에서 정상적으로 입력을 읽을 수 있습니다. 휠의 모드 LED가 **초록색**인지 확인하세요.

PC 모드가 아니라면 다음 순서로 변경합니다.

1. 실행 중인 게임을 완전히 종료합니다.
2. 휠의 `MODE` 버튼을 약 5초 동안 길게 누릅니다.
3. LED가 깜빡이면 `MODE` 버튼을 누른 상태에서 방향 패드로 초록색 PC 모드를 선택합니다.
4. `MODE` 버튼에서 손을 뗍니다.
5. 휠의 USB 케이블을 분리한 뒤 다시 연결합니다.
6. 휠의 모드 LED가 초록색인지 확인합니다.

선택한 모드는 휠 내부 메모리에 저장됩니다.

## 프로그램 실행

### 단일 EXE 실행

Python 설치 없이 다음 파일을 실행할 수 있습니다.

```text
windows/WheelMonitor.exe
```

Windows SmartScreen 경고가 나타나면 `추가 정보`를 누른 뒤 `실행`을 선택하세요. 개인 빌드이며 코드 서명이 없기 때문에 경고가 표시될 수 있습니다.

### Python으로 실행

Python 3가 설치된 환경에서는 다음 배치 파일을 실행합니다.

```text
windows/run_wheel_monitor.bat
```

또는 명령 프롬프트에서 직접 실행합니다.

```powershell
py windows/wheel_monitor.py
```

Python 실행에는 `pyserial` 패키지가 필요합니다.

```powershell
py -m pip install pyserial
```

### macOS에서 실행

배포용 macOS 앱은 다음 파일입니다.

```text
mac/WheelMonitorMac.app.zip
```

압축을 푼 뒤 `WheelMonitorMac.app`을 실행합니다. macOS가 최초 실행을 차단하면 Control-클릭 후 `열기`를 선택하세요. 연결 방식에 따라 입력 모니터링, Bluetooth 또는 USB/HID 권한을 요청할 수 있습니다.

소스 코드로 실행하려면 다음 명령을 사용합니다.

```zsh
cd mac
python3 -m pip install -r requirements.txt
python3 wheel_monitor_mac_qt.py
```

`mac/run_wheel_monitor.command`를 더블클릭해도 됩니다. 앱을 다시 빌드하려면 `mac` 폴더에서 `./build_mac_app.command`를 실행하세요. macOS 버전은 IOKit으로 T98 입력을 직접 읽고 pygame/SDL을 대체 입력 방식으로 사용하며, Windows 버전과 동일한 14바이트 시리얼 프로토콜과 아두이노 스케치를 사용합니다.

## 사용 방법

1. T98을 PC에 연결하고 LED가 초록색인지 확인합니다.
2. `WheelMonitor.exe`를 실행합니다.
3. HID 게임 컨트롤러에서 `자동 선택` 또는 `수동 선택`을 선택합니다.
4. 수동 선택을 사용하는 경우 드롭다운에서 T98 장치를 선택합니다.
5. 아두이노를 USB로 연결합니다.
6. 아두이노 시리얼 패널에서 `새로고침`을 누릅니다.
7. 아두이노의 COM 포트를 선택합니다.
8. 아두이노 코드와 동일한 Baudrate를 설정합니다. 기본값은 `115200`입니다.
9. 전송 주기를 설정합니다. 기본값은 `20ms`입니다.
10. `연결` 버튼을 누릅니다.

## 시리얼 패킷 규칙

각 프레임은 총 14바이트입니다.

```text
[AA 55][데이터 10바이트][55 AA]
```

데이터 영역은 리틀엔디언 `uint16_t` 값 5개로 구성됩니다.

| 바이트 위치 | 값 | 설명 |
|---|---|---|
| 0~1 | 시작 마커 | `AA 55` |
| 2~3 | 스티어링 | `0~65535` |
| 4~5 | 브레이크 | 반전된 `0~65535` |
| 6~7 | 엑셀 | 반전된 `0~65535` |
| 8~9 | 버튼 | 버튼 1~13 비트마스크 |
| 10~11 | 방향 패드 | 각도×100, 중립 `65535` |
| 12~13 | 종료 마커 | `55 AA` |

버튼 비트마스크에서 bit 0은 버튼 1, bit 1은 버튼 2, bit 12는 버튼 13을 나타냅니다.

방향 패드의 대표 값은 다음과 같습니다.

| 방향 | 값 |
|---|---:|
| 위 | 0 |
| 오른쪽 | 9000 |
| 아래 | 18000 |
| 왼쪽 | 27000 |
| 중립 | 65535 |

대각선 방향은 각각 `4500`, `13500`, `22500`, `31500`입니다.

## 아두이노 예제

`arduino_sample.ino`는 다음 작업을 수행합니다.

1. 시작 마커 `AA 55`를 찾습니다.
2. 데이터 10바이트를 읽습니다.
3. 종료 마커 `55 AA`를 확인합니다.
4. 데이터를 5개의 16비트 값으로 변환합니다.
5. 정상적으로 받은 프레임을 PC에 그대로 돌려보냅니다.

Arduino IDE에서 보드와 포트를 선택한 뒤 `arduino_sample.ino`를 업로드하세요. 업로드가 끝난 후 Arduino IDE의 시리얼 모니터는 닫아야 합니다. 하나의 COM 포트는 동시에 여러 프로그램에서 열 수 없습니다.

## 파일 구성

```text
README.md                         영어 및 한국어 설명서
sampleImage.png                   프로그램 화면 이미지
arduino_sample.ino                아두이노 수신 및 에코 예제
windows/wheel_monitor.py          Windows 휠 모니터 및 시리얼 전송 프로그램
windows/run_wheel_monitor.bat     Python 실행용 배치 파일
windows/WheelMonitor.exe          Python 없이 실행 가능한 Windows 프로그램
mac/wheel_monitor_mac_qt.py       macOS Qt/PySide6 프로그램 소스
mac/macos_hid.py                  macOS IOKit 직접 입력 모듈
mac/pyinstaller_no_lipo.py        Xcode 라이선스 없는 패키징 보조 모듈
mac/run_wheel_monitor.command     macOS 소스 실행 파일
mac/build_mac_app.command         macOS 앱 빌드 스크립트
mac/WheelMonitorMac.app.zip       배포용 macOS 앱
```

## 참고 사항

- 휠 또는 아두이노 연결 후 목록에 나타나지 않으면 해당 패널의 `새로고침`을 누르세요.
- Arduino IDE 시리얼 모니터가 열려 있으면 프로그램에서 같은 COM 포트에 연결할 수 없습니다.
- 프로그램과 아두이노의 Baudrate는 반드시 같아야 합니다.
- 다이얼은 휠 내부의 3단 조향 프로필 선택기이며 별도의 게임 입력값으로 제공되지 않습니다.
- MODE 버튼은 호환 모드 설정용이며 일반 게임 버튼값으로 제공되지 않습니다.

---

Copyright © 2026 Jinseong Lee, WCL, INU
