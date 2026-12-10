# software

RC카의 모든 코드입니다. 차 펌웨어, 카메라 펌웨어, 테스트, 시뮬레이터, 노트북 프로그램 RC Cockpit이 들어 있습니다.
차 펌웨어 버전은 2026.12.11.1입니다. 프로그램은 차의 펌웨어 버전이 자기와 다르면 경고하므로, 같은 릴리스의 차 코드와
프로그램을 같이 씁니다. 통신 형식은 [노트북에서 차로](../docs/PROTOCOL-AND-FLOW.md#2-노트북에서-차로)와 [차에서 노트북으로](../docs/PROTOCOL-AND-FLOW.md#3-차에서-노트북으로), 기능 흐름은
[기능 흐름](../docs/PROTOCOL-AND-FLOW.md#6-기능-흐름)에 있습니다.

## 구성

| 경로 | 실행 위치 | 내용 |
| --- | --- | --- |
| `rc_car/` | Arduino UNO | 차 펌웨어. `settings.h`는 1단계 설정입니다. [설명](rc_car/README.md) |
| `rc_cam/` | AI-Thinker ESP32-CAM | 2단계 카메라 펌웨어(Wi-Fi `RC-CAM`). [설명](rc_cam/README.md) |
| `rc_car_tests/` | PC | 아두이노 기능을 흉내 내는 대체 코드로 차 펌웨어를 PC에서 컴파일해 시험합니다: `sh rc_car_tests/run.sh` |
| `rc_car_sim/` | PC | 차 펌웨어를 PC에서 그대로 실행하는 시뮬레이터. RC Cockpit 데모가 씁니다 |
| `WheelMonitor/` | 노트북 | RC Cockpit 소스(Python, PySide6). [설명](WheelMonitor/README.md). 기록은 [WCL-INU/T98F296GTB_WheelMonitor](https://github.com/WCL-INU/T98F296GTB_WheelMonitor)에서 시작합니다 |
| `tools/stage_zips.py` | PC | 릴리스용 차 코드 zip 두 개를 `dist/`에 만듭니다 |

## 1단계와 2단계

두 단계 모두 같은 펌웨어를 씁니다. 2단계는 앞 초음파(Echo D12)와 TCRT5000 바퀴 속도 센서(D2)를 달고
`rc_car/settings.h`에서 켭니다.

```cpp
constexpr bool HAS_FRONT_SONAR = true;
constexpr bool HAS_WHEEL_SPEED = true;
```

둘 중 하나만 달았으면 단 것만 `true`로 둡니다. HC-06은 코드를 바꿀 필요가 없지만, 차에 달기 전에 속도를
115200으로 바꿔야 합니다(`AT+BAUD8`, [WheelMonitor/README.md](WheelMonitor/README.md)의 "HC-06 setup").

## 차 펌웨어 올리기

1. Arduino IDE에서 `rc_car/rc_car.ino`를 엽니다. 폴더 이름은 `rc_car`로 둡니다. 같은 폴더의 다른 파일은 탭으로 열립니다.
2. 라이브러리 `LiquidCrystal I2C`(Frank de Brabander)를 설치합니다. Servo와 Wire는 IDE에 들어 있습니다.
3. 보드는 `Arduino Uno`, 포트는 UNO의 포트를 고릅니다. RC Cockpit이 포트를 잡고 있으면 먼저 끕니다.
4. 2단계는 올리는 동안 D0의 HC-06 TXD 선을 뺐다가 끝나면 다시 꽂습니다.

카메라 펌웨어는 USB-TTL 케이블로 올립니다. 순서는 [rc_cam/README.md](rc_cam/README.md)에 있습니다.

## 릴리스 파일

| 파일 | 내용 |
| --- | --- |
| `rc_car_stage1.zip` | 1단계 설정의 `rc_car/` |
| `rc_car_stage2.zip` | 2단계 설정의 `rc_car/`와 `rc_cam/` |
| `RCCockpit-windows.zip`, `RCCockpit-mac.zip` | 파이썬 없이 실행되는 RC Cockpit |
| `RCCockpitDemo-windows.zip`, `RCCockpitDemo-mac.zip` | 가상의 차와 키보드로 동작하는 같은 프로그램 |

## 릴리스 만들기

이 폴더(`software/`)에서 실행합니다.

1. 테스트: `sh rc_car_tests/run.sh`, 그리고 [WheelMonitor/README.md](WheelMonitor/README.md)에 있는 RC Cockpit 테스트.
2. 차 펌웨어가 바뀌면 `rc_car/settings.h`의 `SKETCH_VERSION`과 `WheelMonitor/carlink/protocol.py`의
   `EXPECTED_SKETCH_VERSION`을 함께 올립니다. RC Cockpit 테스트가 둘을 비교합니다.
3. RC Cockpit zip 네 개를 [WheelMonitor/README.md](WheelMonitor/README.md)대로 빌드해 `dist/`에 둡니다(Windows용은 Windows에서).
4. `python3 tools/stage_zips.py`가 `dist/rc_car_stage1.zip`, `dist/rc_car_stage2.zip`을 만듭니다.
5. `gh release create <버전> dist/*.zip --title <버전>`. `<버전>`은 차 펌웨어 버전입니다.

`dist/`는 git에 넣지 않습니다.

## 이번 릴리스(2026.12.11.1)에서 확인한 것

- Arduino UNO용 컴파일(arduino:avr 1.8.8):
  - 1단계: 프로그램 23,694바이트(73%), RAM 1,442바이트(70%).
  - 2단계: 프로그램 24,318바이트(75%), RAM 1,454바이트(70%).
- `rc_cam`은 ESP32-CAM용으로 컴파일됩니다(esp32 코어 3.3.12, Huge APP): 1,026,445바이트(32%). 2026-12-08에 쟀고, 그 뒤로 바뀌지 않았습니다.
- `rc_car_tests` 164개가 1단계, 2단계 설정 모두에서 통과합니다.
- RC Cockpit 테스트 878개가 통과합니다.
- 실차(2026-12-09):
  - 1단계 부품 점검과, 바퀴를 띄운 상태의 모터와 조향을 확인했습니다.
  - 시동 20번 동안 재시작이 없었습니다.
  - 조향 범위와 방향, 자동 전조등 기준값은 실차에서 맞췄습니다.
  - 주행 시험 기록은 없습니다.
- 2026.12.11.1에서 더한 앞 장애물 감속과 긴급 제동은 PC 테스트만 했고, 실차에서는 확인하지 않았습니다.
