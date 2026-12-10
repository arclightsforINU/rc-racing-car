# RC 레이싱카

레이싱 휠(Thrustmaster T98 Ferrari 296 GTB)과 페달로 노트북 프로그램을 거쳐 아두이노 RC카를 운전하는 수업 팀
프로젝트입니다(평가 2026-12-09). 이 저장소에는 회로 설계, 3D 모델과 설계 페이지, 차량 펌웨어, 카메라 펌웨어,
노트북 조종 프로그램이 모두 들어 있습니다.

- 설계 페이지(배선도, 부품, 3D, 점검, 코드): <https://claude.ai/artifact/Hm8XYMpYf65RgekkQyTgw2>
- 바로 실행하는 프로그램과 차 코드: [최신 릴리스](https://github.com/arclightsforINU/rc-racing-car/releases/latest)

## 동작 구조

```
레이싱 휠 --USB--> 노트북 RC Cockpit --USB 시리얼(1단계) 또는 HC-06 블루투스(2단계)--> Arduino UNO
                        ^                                                                  |
                        +------------------ 차 상태 (50ms마다 24바이트) ---------------------+
                                                       UNO -> ESC와 모터, 조향 서보, 조명, 와이퍼, 부저, LCD

ESP32-CAM --Wi-Fi 영상--> 노트북 RC Cockpit (2단계)
```

- 노트북은 20ms마다 핸들, 페달, 버튼 값을 14바이트 [조종 신호](docs/PROTOCOL-AND-FLOW.md#21-조종-신호)로 보냅니다. 이 형식은 원본
  WheelMonitor 그대로입니다.
- 차는 50ms마다 기어, 출력 상한, 센서 값, 고장 상태를 24바이트 [상태 신호](docs/PROTOCOL-AND-FLOW.md#31-상태-신호)로 돌려보냅니다.
- 그 밖에 [로그인 신호](docs/PROTOCOL-AND-FLOW.md#22-로그인-신호), [점검 신호](docs/PROTOCOL-AND-FLOW.md#23-점검-신호), [콘솔 문장](docs/PROTOCOL-AND-FLOW.md#32-콘솔-문장)을 추가했습니다.
- **1단계**: 아두이노 R3 키트 부품만 쓰고 노트북과 USB로 연결합니다. 평가에 낸 차입니다.
- **2단계**: 디바이스마트 추가 부품(HC-06 블루투스, ESP32-CAM 카메라, 앞 초음파, TCRT5000 바퀴 속도 센서,
  AA 9V 전원, 리포 경보기)을 더합니다. 차 코드는 같고 `settings.h`의 두 줄만 바꿉니다.

## 상세 명세

| 알고 싶은 것 | 문서 |
| --- | --- |
| 전체 연결 구조 | [전체 연결](docs/PROTOCOL-AND-FLOW.md#1-전체-연결) |
| 노트북 -> 차 신호(조종, 로그인, 점검) | [노트북에서 차로](docs/PROTOCOL-AND-FLOW.md#2-노트북에서-차로) |
| 차 -> 노트북 신호(상태, 콘솔 문장) | [차에서 노트북으로](docs/PROTOCOL-AND-FLOW.md#3-차에서-노트북으로) |
| 차 펌웨어 파일별 역할과 반복 순서 | [차 펌웨어 코드 명세](docs/PROTOCOL-AND-FLOW.md#4-차-펌웨어-코드-명세) |
| RC Cockpit 폴더별 역할 | [RC Cockpit 코드 명세](docs/PROTOCOL-AND-FLOW.md#5-rc-cockpit-코드-명세) |
| 운전, 시동, 기어, 로그인, 회로 점검, 카메라 흐름 | [기능 흐름](docs/PROTOCOL-AND-FLOW.md#6-기능-흐름) |
| 고장 때 차의 동작 | [안전 동작](docs/PROTOCOL-AND-FLOW.md#67-안전-동작) |
| 핀, 조정값 | [`software/rc_car/settings.h`](software/rc_car/settings.h) |
| 카메라 HTTP 주소 | [rc_cam/README.md](software/rc_cam/README.md) |
| 배선도, 부품 자리, 3D | [설계 페이지](https://claude.ai/artifact/Hm8XYMpYf65RgekkQyTgw2), [design/README.md](design/README.md) |
| 차량 부품 조사와 설계값 근거 | [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) |

## 폴더 구조

| 경로 | 내용 | 설명서 |
| --- | --- | --- |
| `software/rc_car/` | 차 Arduino UNO 펌웨어(C++) | [rc_car/README.md](software/rc_car/README.md) |
| `software/rc_cam/` | 2단계 ESP32-CAM 카메라 펌웨어(C++) | [rc_cam/README.md](software/rc_cam/README.md) |
| `software/rc_car_tests/` | 차 펌웨어를 보드 없이 PC에서 돌리는 테스트 | [software/README.md](software/README.md) |
| `software/rc_car_sim/` | 차 펌웨어를 PC에서 그대로 실행하는 시뮬레이터(데모용) | [software/README.md](software/README.md) |
| `software/WheelMonitor/` | 노트북 조종 프로그램 RC Cockpit(Python) | [WheelMonitor/README.md](software/WheelMonitor/README.md) |
| `software/tools/` | 릴리스용 차 코드 zip 도구 | [software/README.md](software/README.md) |
| `design/` | 설계 페이지 원본, 생성 스크립트, 빌드된 페이지 | [design/README.md](design/README.md) |
| `docs/` | 차량 환경 조사, 덮개 담당 팀원용 설명서, 2단계 부품 주문 목록 | [docs/README.md](docs/README.md) |

## 기술 스택

| 분야 | 사용한 것 |
| --- | --- |
| 차 펌웨어 | C++(Arduino 프레임워크), `Servo`, `Wire`, `LiquidCrystal_I2C`, AVR 워치독, Arduino IDE와 `arduino-cli` |
| 차 펌웨어 검증 | 아두이노 기능을 흉내 내는 대체 코드로 PC에서 컴파일하는 테스트(`c++ -std=c++11`), 실제 펌웨어를 PC에서 실행하는 시뮬레이터(SITL) |
| 카메라 펌웨어 | C++, arduino-esp32 3.3 코어, `esp_camera`, `WiFi`(카메라가 자체 Wi-Fi를 열고 MJPEG 영상을 HTTP로 전송) |
| 통신 | USB 시리얼 115200bps, HC-06 블루투스 시리얼(같은 형식), Wi-Fi(카메라) |
| 노트북 프로그램 | Python 3.12, PySide6(Qt 6)와 QML(Qt Quick), `pyserial`, `pygame-ce`, `numpy`, OpenCV |
| 얼굴 인식 로그인 | OpenCV YuNet(얼굴 찾기)과 SFace(얼굴 비교) ONNX 모델 |
| 핸들 입력 | macOS IOKit HID, Windows winmm 조이스틱 API(원본 WheelMonitor 방식) |
| 소리 | `numpy`로 직접 합성한 시작음과 주행음, Kenney UI 효과음(CC0), OpenGameArt 엔진 녹음(CC0), macOS `say` 안내 음성 |
| 디자인 자원 | Pretendard, JetBrains Mono 글꼴, Lucide, Tabler, Material Design Icons |
| 빌드와 테스트 | PyInstaller(Windows exe, macOS app), `uv`, pytest |
| 설계 페이지 | HTML, CSS, JavaScript, Python 생성 스크립트(SVG 배선도), three.js 0.147(3D), Playwright(캡처) |
| 차체 측정 | 라이다 3D 스캔(Scaniverse), 자 실측 |
| 협업 | Git, GitHub(저장소, Releases), `gh` CLI |

## 바로 써 보기

1. [최신 릴리스](https://github.com/arclightsforINU/rc-racing-car/releases/latest)에서 zip을 받습니다.

   | 파일 | 내용 |
   | --- | --- |
   | `rc_car_stage1.zip` | 1단계 설정의 차 코드 |
   | `rc_car_stage2.zip` | 2단계 설정의 차 코드와 카메라 코드 |
   | `RCCockpit-windows.zip`, `RCCockpit-mac.zip` | 파이썬 없이 실행되는 노트북 프로그램 |
   | `RCCockpitDemo-windows.zip`, `RCCockpitDemo-mac.zip` | 차와 핸들 없이 키보드로 써 보는 데모 |

2. 차 코드는 Arduino IDE로 UNO에 올립니다. 순서는 [software/README.md](software/README.md)에 있습니다.
3. 프로그램 실행과 첫 설정은 [software/WheelMonitor/README.md](software/WheelMonitor/README.md)에 있습니다.
4. 차 코드와 프로그램은 같은 릴리스의 것을 씁니다. 프로그램은 차 코드 버전이 다르면 경고합니다.

## 주요 설계 결정

- **단계 구분**: 추가 부품이 평가일 전에 도착할지 알 수 없어서, 키트 부품만으로 완성되는 1단계를 평가용으로 정하고
  2단계는 부품이 오면 더하도록 나눴습니다.
- **안전 여유**: 인두, 멀티미터가 없고 주행 시험도 할 수 없는 조건이었습니다. 그래서 조종 신호가 0.3초 끊기면
  정지, 멈춘 보드는 워치독으로 재시작, LCD 통신이 멈추면 LCD만 끄고 주행 유지, 가변저항으로 정하는 최대 출력
  상한을 넣었습니다([안전 동작](docs/PROTOCOL-AND-FLOW.md#67-안전-동작)).
- **핀 배정(1단계)**: D9 ESC, D10 조향, D3 와이퍼(SG90), D5 전조등, D6 미등과 브레이크등, D4 왼쪽 깜빡이,
  D7 오른쪽 깜빡이, D13 후진등, D8 초음파 Trig, D11 뒤 초음파 Echo, A0 가변저항, A1 부저(220 ohm), A2 조도
  센서, A4/A5 LCD. 2단계는 D12 앞 초음파 Echo, D2 TCRT5000, D0/D1 HC-06을 더합니다.
- **배선**: 키트 830 브레드보드의 전원 레일을 떼어 앞뒤 LED 접지띠로 씁니다. 톱이 없어서 자르지 않고 통째로
  쓰는 배치입니다. 선마다 번호와 색을 정해 설계 페이지 그림과 실제 배선을 맞췄습니다.
- **출력**: 가변저항이 최대 출력을 0~100%(2% 단위)로 정하고, 기어마다 그중 일부를 씁니다(후진 60, 1단 50,
  2단 71, 3단 100%, 등비). 페달은 밟은 양의 4분의 1마다 출력이 두 배가 되는 곡선입니다([기어와 출력](docs/PROTOCOL-AND-FLOW.md#63-기어와-출력)).
- **덮개 없이도 동작**: 덮개(레이저 커팅 v5)가 제때 완성되지 않을 수 있어서, 모든 1단계 기능이 덮개 없이도
  동작하도록 부품 자리를 정했습니다.
- **간섭 해결**: 노트북 USB 케이블이 뒤 초음파 거치대에 막히는 문제는, 거치대를 판 뒤쪽 선반으로 옮기고 덮개를
  7mm 올려 해결했습니다.

## 검증한 것과 하지 않은 것

- 자동 테스트: 차 펌웨어 156개(1단계, 2단계 설정 모두), 노트북 프로그램 876개.
- 2026-12-09 실차:
  - 1단계 부품을 하나씩 켜는 점검을 했고, 바퀴를 띄운 상태에서 모터와 조향을 확인했습니다.
  - 시동할 때 보드가 재시작되던 결함을 고친 뒤, 시동 20번 동안 재시작이 없었습니다.
  - 조향 범위와 방향, 자동 전조등 기준값은 실차에 맞춰 조정했습니다.
  - 2단계는 HC-06 양방향 통신 시험과 카메라 펌웨어 업로드까지 했습니다.
- 이 저장소의 기록에는 실제 주행 시험 결과가 없습니다.

## 담당

- 회로 설계, 차체 측정, 3D 모델과 설계 페이지, 차 펌웨어, 카메라 펌웨어, RC Cockpit, 추가 부품 선정:
  저장소 소유자(arclightsforINU)
- 차체 덮개(레이저 커팅 v5) 설계와 제작: 팀원. 원본 도면은 이 저장소에 없습니다.
- 원본 휠 프로그램 WheelMonitor: Jinseong Lee(WCL, INU), MIT. RC Cockpit은 그 핸들 읽기 부분을 이어받았습니다.

## 라이선스와 공개하지 않은 것

- `software/WheelMonitor/`는 MIT 라이선스입니다([LICENSE](software/WheelMonitor/LICENSE)).
- 그 밖의 파일에는 별도 라이선스를 정하지 않았습니다.
- 원본 차 모델(CC BY-NC-ND)에서 나온 3D 프린트 덮개 파일과 팀원의 덮개 원본 도면은 공개하지 않습니다.
