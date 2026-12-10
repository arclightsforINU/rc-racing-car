<p align="center">
  <img src="docs/images/banner.webp" alt="RC 레이싱카: 레이싱 휠과 페달로 운전하는 아두이노 RC카" width="100%">
</p>

<p align="center">
  <a href="https://github.com/arclightsforINU/rc-racing-car/releases/latest"><img src="https://img.shields.io/github/v/release/arclightsforINU/rc-racing-car?label=release&color=e8820c" alt="최신 릴리스"></a>
  <a href="software/rc_car"><img src="https://img.shields.io/badge/Arduino_UNO-C%2B%2B-00979D?logo=arduino&logoColor=white" alt="Arduino UNO, C++"></a>
  <a href="software/WheelMonitor"><img src="https://img.shields.io/badge/Python_3.12-PySide6_%2F_QML-3776AB?logo=python&logoColor=white" alt="Python 3.12, PySide6/QML"></a>
  <a href="software/rc_cam"><img src="https://img.shields.io/badge/ESP32--CAM-Wi--Fi_video-E7352C?logo=espressif&logoColor=white" alt="ESP32-CAM"></a>
  <a href="design"><img src="https://img.shields.io/badge/three.js-3D-000000?logo=threedotjs&logoColor=white" alt="three.js"></a>
</p>

<p align="center">
  <a href="https://arclightsforinu.github.io/rc-racing-car/"><b>설계 사이트</b></a> &nbsp;&middot;&nbsp;
  <a href="https://github.com/arclightsforINU/rc-racing-car/releases/latest"><b>최신 릴리스</b></a> &nbsp;&middot;&nbsp;
  <a href="docs/PROTOCOL-AND-FLOW.md"><b>통신 규약과 기능 흐름</b></a>
</p>

# RC 레이싱카

레이싱 휠(Thrustmaster T98 Ferrari 296 GTB)과 페달로 노트북 프로그램을 거쳐 아두이노 RC카를 운전하는 수업 팀
프로젝트입니다(평가 2026-12-09). 회로 설계, 3D 모델과 설계 사이트, 차 펌웨어, 카메라 펌웨어, 노트북 조종
프로그램이 모두 이 저장소에 있습니다.

Changwoo Park, INU Embedded Systems Engineering

<table>
<tr>
<td width="50%"><img src="docs/images/car.jpg" alt="1단계 배선을 꽂는 중인 차"><br><b>차</b> &nbsp;1단계 배선을 꽂는 중인 실제 차</td>
<td width="50%"><a href="software/WheelMonitor"><img src="software/WheelMonitor/docs/drive.png" alt="RC Cockpit 주행 화면"></a><br><b>RC Cockpit</b> &nbsp;계기판, 로그인, 진단, 카메라를 담은 노트북 프로그램</td>
</tr>
<tr>
<td width="50%"><a href="https://arclightsforinu.github.io/rc-racing-car/#stage1-check"><img src="docs/images/site-check.jpg" alt="설계 사이트의 1단계 점검"></a><br><b>설계 사이트</b> &nbsp;기능을 고르면 그 회로만 진하게 보이는 점검 화면</td>
<td width="50%"><a href="https://arclightsforinu.github.io/rc-racing-car/#board3d"><img src="docs/images/board-3d.jpg" alt="보드와 부품 3D 모델"></a><br><b>3D 모델</b> &nbsp;실측 치수로 만든 보드와 차, 단계와 회로 강조 전환</td>
</tr>
</table>

## 문서

<table>
<tr>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/SITE-7d4cc2?style=flat-square" alt="SITE"><br><a href="https://arclightsforinu.github.io/rc-racing-car/"><b>설계 사이트</b></a><br><sub>배선도, 부품별 연결, 보드와 차 3D, 기능별 점검</sub></td>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/SPEC-2f6fd6?style=flat-square" alt="SPEC"><br><a href="docs/PROTOCOL-AND-FLOW.md"><b>통신 규약과 기능 흐름</b></a><br><sub>신호 형식, 파일별 역할, 기능마다의 동작 도식</sub></td>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/REPORT-5b6472?style=flat-square" alt="REPORT"><br><a href="docs/ROLE-AND-STACK.md"><b>역할과 기술 스택</b></a><br><sub>맡은 역할과 사용한 기술, 보고서 형식</sub></td>
</tr>
<tr>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/FIRMWARE-e8820c?style=flat-square" alt="FIRMWARE"><br><a href="software/rc_car/README.md"><b>차 펌웨어</b></a><br><sub>Arduino UNO C++, 바꿀 수 있는 값</sub></td>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/APP-2f6fd6?style=flat-square" alt="APP"><br><a href="software/WheelMonitor/README.md"><b>RC Cockpit</b></a><br><sub>노트북 조종 프로그램의 화면, 실행, 빌드</sub></td>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/CAMERA-1f9d55?style=flat-square" alt="CAMERA"><br><a href="software/rc_cam/README.md"><b>카메라 펌웨어</b></a><br><sub>ESP32-CAM 올리기, HTTP 주소 (2단계)</sub></td>
</tr>
<tr>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/BUILD-5b6472?style=flat-square" alt="BUILD"><br><a href="software/README.md"><b>코드 올리기와 릴리스</b></a><br><sub>1·2단계 설정, 차에 올리는 순서, 테스트</sub></td>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/DESIGN-7d4cc2?style=flat-square" alt="DESIGN"><br><a href="design/README.md"><b>설계 사이트 만들기</b></a><br><sub>생성 스크립트, 빌드와 게시</sub></td>
<td width="33%" valign="top"><img src="https://img.shields.io/badge/RESEARCH-5b6472?style=flat-square" alt="RESEARCH"><br><a href="docs/ENVIRONMENT.md"><b>차량 환경 조사</b></a><br><sub>구동계 부품, 전원 계획, 설계값 근거</sub></td>
</tr>
</table>

<details>
<summary><b>알고 싶은 것으로 찾기</b></summary>

| 알고 싶은 것 | 문서 |
| --- | --- |
| 전체 연결 구조 | [전체 연결](docs/PROTOCOL-AND-FLOW.md#1-전체-연결) |
| 노트북 -> 차 신호(조종, 로그인, 점검) | [노트북에서 차로](docs/PROTOCOL-AND-FLOW.md#2-노트북에서-차로) |
| 차 -> 노트북 신호(상태, 콘솔 문장) | [차에서 노트북으로](docs/PROTOCOL-AND-FLOW.md#3-차에서-노트북으로) |
| 차 펌웨어 파일별 역할과 반복 순서 | [차 펌웨어 코드 명세](docs/PROTOCOL-AND-FLOW.md#4-차-펌웨어-코드-명세) |
| RC Cockpit 폴더별 역할 | [RC Cockpit 코드 명세](docs/PROTOCOL-AND-FLOW.md#5-rc-cockpit-코드-명세) |
| 운전, 시동, 기어, 로그인, 회로 점검, 카메라 흐름 | [기능 흐름](docs/PROTOCOL-AND-FLOW.md#6-기능-흐름) |
| 앞 장애물 감속과 긴급 제동(2단계) | [앞 장애물](docs/PROTOCOL-AND-FLOW.md#64-앞-장애물) |
| 고장 때 차의 동작 | [안전 동작](docs/PROTOCOL-AND-FLOW.md#68-안전-동작) |
| 핀, 조정값 | [`software/rc_car/settings.h`](software/rc_car/settings.h) |
| 카메라 HTTP 주소 | [rc_cam/README.md](software/rc_cam/README.md) |
| 배선도, 부품 자리, 3D | [설계 사이트](https://arclightsforinu.github.io/rc-racing-car/), [design/README.md](design/README.md) |
| 차량 부품 조사와 설계값 근거 | [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) |

</details>

## 동작 구조

```mermaid
flowchart LR
    wheel["T98 레이싱 휠<br>핸들, 페달, 버튼"] -->|USB| app["노트북<br>RC Cockpit"]
    app <-->|"조종 신호 14바이트, 20ms마다<br>상태 신호 24바이트, 50ms마다"| uno["RC카<br>Arduino UNO"]
    sensors["초음파, 조도 센서, 가변저항<br>2단계: 앞 초음파, 바퀴 속도"] --> uno
    uno --> drive["ESC와 모터<br>조향 서보"]
    uno --> body["조명, 와이퍼<br>부저, LCD"]
    cam["ESP32-CAM<br>2단계"] -.->|Wi-Fi 영상| app
    classDef car fill:#e8820c,stroke:#b86506,color:#fff
    classDef input fill:#8a94a3,stroke:#5b6472,color:#fff
    classDef laptop fill:#2f6fd6,stroke:#1f4fa0,color:#fff
    classDef part fill:#fdf0e1,stroke:#e8820c,color:#151a22
    classDef stage2 fill:#1f9d55,stroke:#15703c,color:#fff
    class wheel input
    class app laptop
    class uno car
    class sensors,drive,body part
    class cam stage2
```

- 노트북과 차는 1단계에서 USB 선, 2단계에서 HC-06 블루투스로 연결합니다. 신호 형식은 같습니다.
- 조종 신호는 원본 WheelMonitor 형식 그대로입니다([조종 신호](docs/PROTOCOL-AND-FLOW.md#21-조종-신호)). 상태 신호, [로그인 신호](docs/PROTOCOL-AND-FLOW.md#22-로그인-신호),
  [점검 신호](docs/PROTOCOL-AND-FLOW.md#23-점검-신호), [콘솔 문장](docs/PROTOCOL-AND-FLOW.md#32-콘솔-문장)은 이 프로젝트에서 추가했습니다.

## 1단계와 2단계

|  | 1단계 (평가에 낸 차) | 2단계 |
| --- | --- | --- |
| 부품 | 아두이노 R3 키트 | 1단계 + HC-06, ESP32-CAM, 앞 초음파, TCRT5000, AA 9V 홀더, BX100 리포 경보기 |
| 노트북 연결 | USB 선 | HC-06 블루투스 |
| 보드 전원 | 노트북 USB | AA 건전지 6개(9V) |
| 카메라 | 없음 | 카메라 자체 Wi-Fi로 노트북에 영상 |
| 안전 기능 | 통신 끊김 정지, 출력 상한, 뒤 초음파 | 1단계 + [앞 장애물 감속과 긴급 제동](docs/PROTOCOL-AND-FLOW.md#64-앞-장애물) |
| 차 코드 | 같은 코드 | `settings.h`의 `HAS_FRONT_SONAR`, `HAS_WHEEL_SPEED`를 `true`로 |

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

> [!IMPORTANT]
> 차 코드와 프로그램은 같은 릴리스의 것을 씁니다. 프로그램은 차 코드 버전이 다르면 경고합니다.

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
| 설계 페이지 | HTML, CSS, JavaScript, Python 생성 스크립트(SVG 배선도), three.js 0.147(3D), Playwright(캡처), GitHub Pages(게시) |
| 차체 측정 | 라이다 3D 스캔(Scaniverse), 자 실측 |
| 협업 | Git, GitHub(저장소, Releases, Pages), `gh` CLI |

## 주요 설계 결정

| 결정 | 이유 |
| --- | --- |
| 키트 부품만으로 완성되는 1단계를 평가용으로, 추가 부품은 2단계로 | 추가 부품이 평가일 전에 도착할지 알 수 없었습니다 |
| 조종 신호 0.3초 끊김 정지, 워치독 재시작, LCD 고장 때 LCD만 끄기, 가변저항 출력 상한 | 인두, 멀티미터가 없고 주행 시험도 못 하는 조건이라 고장이 나도 차가 멈추게 했습니다([안전 동작](docs/PROTOCOL-AND-FLOW.md#68-안전-동작)) |
| 기어마다 최대 출력의 일부만 사용(후진 60, 1단 50, 2단 71, 3단 100%) | 페달은 밟은 양의 4분의 1마다 출력이 두 배인 곡선이라, 낮은 단에서 섬세하게 조종됩니다([기어와 출력](docs/PROTOCOL-AND-FLOW.md#63-기어와-출력)) |
| 830 브레드보드의 전원 레일을 떼어 앞뒤 LED 접지띠로 | 톱이 없어 자르지 않고 통째로 쓰는 배치입니다 |
| 선마다 번호와 색을 정함 | 설계 사이트 그림과 실제 배선, 프로그램의 회로 점검이 같은 번호를 씁니다 |
| 모든 1단계 기능이 덮개 없이도 동작 | 덮개(레이저 커팅 v5)가 제때 완성되지 않을 수 있었습니다 |
| 뒤 초음파 거치대를 판 뒤 선반으로, 덮개 7mm 올림 | 노트북 USB 케이블이 거치대에 막혔습니다 |

핀 배정:

| 용도 | 핀 |
| --- | --- |
| 구동 | D9 ESC, D10 조향 서보 |
| 조명 | D5 전조등, D6 미등과 브레이크등, D4 왼쪽 깜빡이, D7 오른쪽 깜빡이, D13 후진등 |
| 그 밖의 출력 | D3 와이퍼(SG90), A1 부저(220 ohm), A4/A5 LCD |
| 센서 | D8 초음파 Trig, D11 뒤 초음파 Echo, A0 가변저항, A2 조도 센서 |
| 2단계 추가 | D12 앞 초음파 Echo, D2 TCRT5000, D0/D1 HC-06 |

## 검증한 것과 하지 않은 것

- 자동 테스트: 차 펌웨어 164개(1단계, 2단계 설정 모두), 노트북 프로그램 878개.
- 2026-12-09 실차:
  - 1단계 부품을 하나씩 켜는 점검을 했고, 바퀴를 띄운 상태에서 모터와 조향을 확인했습니다.
  - 시동할 때 보드가 재시작되던 결함을 고친 뒤, 시동 20번 동안 재시작이 없었습니다.
  - 조향 범위와 방향, 자동 전조등 기준값은 실차에 맞춰 조정했습니다.
  - 2단계는 HC-06 양방향 통신 시험과 카메라 펌웨어 업로드까지 했습니다.

> [!WARNING]
> 2단계 앞 장애물 감속과 긴급 제동(2026-12-11 추가)은 PC 테스트만 했고 실차에서는 아직 확인하지 않았습니다.
> 이 저장소의 기록에는 실제 주행 시험 결과가 없습니다.

## 담당

- 회로 설계, 차체 측정, 3D 모델과 설계 사이트, 차 펌웨어, 카메라 펌웨어, RC Cockpit, 추가 부품 선정:
  Changwoo Park, INU Embedded Systems Engineering(GitHub [arclightsforINU](https://github.com/arclightsforINU)). 자세한 역할과 기술 스택은 [역할과 기술 스택](docs/ROLE-AND-STACK.md)에 있습니다.
- 차체 덮개(레이저 커팅 v5) 설계와 제작: 팀원. 원본 도면은 이 저장소에 없습니다.
- 원본 휠 프로그램 WheelMonitor: Jinseong Lee(WCL, INU), MIT. RC Cockpit은 그 핸들 읽기 부분을 이어받았습니다.

## 라이선스와 공개하지 않은 것

- `software/WheelMonitor/`는 MIT 라이선스입니다([LICENSE](software/WheelMonitor/LICENSE)).
- 그 밖의 파일에는 별도 라이선스를 정하지 않았습니다.
- 원본 차 모델(CC BY-NC-ND)에서 나온 3D 프린트 덮개 파일과 팀원의 덮개 원본 도면은 공개하지 않습니다.
