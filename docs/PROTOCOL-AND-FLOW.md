# 통신 규약, 코드 명세, 기능 흐름

RC Cockpit(노트북), 차 펌웨어(Arduino UNO), 카메라 펌웨어(ESP32-CAM) 사이에 오가는 데이터의 형식과, 각 기능이
어느 코드를 거쳐 동작하는지 정리한 문서입니다. 숫자의 기준은 코드입니다. 형식은 `software/rc_car/wheel_link.h`,
`software/rc_car/status_frame.h`, `software/WheelMonitor/carlink/protocol.py`에, 설정값은
`software/rc_car/settings.h`에 있습니다.

## 차례

1. [전체 연결](#1-전체-연결)
2. [노트북에서 차로](#2-노트북에서-차로): [조종 신호](#21-조종-신호), [로그인 신호](#22-로그인-신호), [점검 신호](#23-점검-신호)
3. [차에서 노트북으로](#3-차에서-노트북으로): [상태 신호](#31-상태-신호), [콘솔 문장](#32-콘솔-문장)
4. [차 펌웨어 코드 명세](#4-차-펌웨어-코드-명세)
5. [RC Cockpit 코드 명세](#5-rc-cockpit-코드-명세)
6. [기능 흐름](#6-기능-흐름): [운전](#61-운전-한-번의-흐름), [시동](#62-시동), [기어와 출력](#63-기어와-출력), [앞 장애물](#64-앞-장애물), [로그인](#65-로그인), [회로 점검](#66-회로-점검), [카메라](#67-카메라), [안전 동작](#68-안전-동작)

## 1. 전체 연결

```mermaid
flowchart LR
    t98["T98 핸들"] -->|USB| wheel
    cam["ESP32-CAM<br>카메라 펌웨어"] -.->|"MJPEG 영상<br>Wi-Fi RC-CAM, 포트 81"| carcam
    subgraph cockpit["RC Cockpit (노트북)"]
        wheel["wheel/<br>핸들 읽기"] --> bridge["app/bridge.py<br>20ms마다 Cockpit 실행"]
        carcam["carcam/<br>카메라 (2단계)"] --> bridge
        bridge <--> qml["app/qml/<br>화면"]
        bridge <--> carlink["carlink/<br>통신 스레드, 상태 해석,<br>소리, 기록, 회로 점검"]
    end
    carlink <-->|"노트북 -> 차: 14바이트 신호 3종<br>차 -> 노트북: 상태 24바이트, 콘솔 문장"| link
    subgraph uno["Arduino UNO 차 펌웨어"]
        link["wheel_link<br>수신과 검사"] --> drive["drive<br>기어, 출력, ESC, 조향"]
        link --> acc["accessories<br>조명, 와이퍼, 부저"]
        link --> face["face<br>LCD 표정"]
        sonar["sonar<br>초음파"] --> drive
        drive --> status["status_frame<br>상태 신호를 노트북으로"]
        acc --> status
    end
    classDef input fill:#8a94a3,stroke:#5b6472,color:#fff
    classDef part fill:#fdf0e1,stroke:#e8820c,color:#151a22
    classDef pc fill:#e6eefb,stroke:#2f6fd6,color:#151a22
    classDef s2 fill:#e3f4ea,stroke:#1f9d55,color:#151a22
    classDef stage2 fill:#1f9d55,stroke:#15703c,color:#fff
    class t98 input
    class cam stage2
    class wheel,bridge,qml,carlink pc
    class carcam s2
    class link,drive,acc,face,sonar,status part
    style cockpit fill:#2f6fd614,stroke:#2f6fd6
    style uno fill:#e8820c14,stroke:#e8820c
```

- 1단계는 USB 시리얼, 2단계는 HC-06 블루투스 시리얼로 연결합니다. 둘 다 115200bps이고 같은 형식을 씁니다.
  프로그램은 어느 쪽인지 구분하지 않고 포트만 고릅니다.
- 모든 숫자는 little-endian(낮은 바이트 먼저)입니다.

## 2. 노트북에서 차로

세 종류 모두 14바이트이고, 차는 하나의 수신 창으로 시작 표시(`AA 55`, `AA 56`, `AA 57`)를 보고 구분합니다.

### 2.1 조종 신호

원본 WheelMonitor(조교가 쓰던 프로그램)의 형식을 그대로 씁니다. 원본의 `arduino_sample.ino`가 받던 것과
바이트 단위로 같아서, 원본 프로그램으로도 이 차를 운전할 수 있습니다.

| 바이트 | 내용 | 값 |
| --- | --- | --- |
| 0-1 | 시작 | `AA 55` |
| 2-3 | 조향 | u16, 0 왼쪽 끝, 32768 가운데, 65535 오른쪽 끝 |
| 4-5 | 브레이크 페달 | u16, 0 뗌, 65535 끝까지 |
| 6-7 | 가속 페달 | u16, 0 뗌, 65535 끝까지 |
| 8-9 | 버튼 | u16, 버튼 n은 비트 n-1 |
| 10-11 | 방향 패드 | u16, 위에서 시계 방향 각도 x 100(0, 9000, 18000, 27000), 65535 가운데 |
| 12-13 | 끝 | `55 AA` |

- 20ms마다 보냅니다. 차는 300ms(`LINK_TIMEOUT_MS`) 동안 조종 신호가 없으면 통신이 끊긴 것으로 보고 멈춥니다.
- 로그인하지 않았거나 게스트이면 프로그램은 중립 값(조향 가운데, 페달 0, 버튼 0)을 보냅니다.

차가 쓰는 버튼:

| 버튼 | 기능 |
| --- | --- |
| 1, 2 (패들) | 기어 내림, 올림 |
| 3 | 전조등: 끔 -> 켬 -> 자동 |
| 4 | 와이퍼: 끔 -> 간헐 -> 연속 |
| 5 | 비상등 |
| 6 | 경적(누르는 동안 부저) |
| 13 | 시동 |
| 방향 패드 위 / 왼쪽 / 오른쪽 | 상향등(누르는 동안) / 왼쪽, 오른쪽 깜빡이 3번 |

버튼 7~12는 노트북에서만 씁니다(화면 전환, 정보 넘기기, 페이지 이동, 알림 닫기, 음소거).

### 2.2 로그인 신호

원본에 없던 신호로, 이 프로젝트에서 추가했습니다.

| 바이트 | 내용 |
| --- | --- |
| 0-1 | `AA 56` |
| 2 | 아래 4비트: 신호 종류(1 환영, 2 거부, 3 잠김, 4 작별, 5 인사), 위 4비트: 순번 0~15 |
| 3-10 | 이름 8글자(ASCII 0x20~0x7E, 남는 칸은 0x00). 한글 이름은 로마자로 바꿔 보냄 |
| 11 | 2~10번 바이트의 XOR |
| 12-13 | `55 AA` |

- 로그인, PIN 틀림, 잠김, 로그아웃, 카메라 인사 때마다 3번 보냅니다. 블루투스에서 하나를 잃어도 신호가 남습니다.
- 차는 순번이 지난번과 다를 때만 실행합니다(부저 멜로디와 LCD 문구). 이 신호는 통신 유지에는 세지 않습니다.

### 2.3 점검 신호

회로 점검용으로 추가한 신호입니다.

| 바이트 | 내용 |
| --- | --- |
| 0-1 | `AA 57` |
| 2 | 부품: 0 없음, 1 전조등, 2 미등, 3 왼쪽 깜빡이, 4 오른쪽 깜빡이, 5 후진등, 6 부저, 7 조향, 8 와이퍼, 9 ESC, 10 LCD |
| 3 | 세기 0~100(조향은 0 왼쪽 끝, 50 가운데, 100 오른쪽 끝) |
| 4-10 | 0 |
| 11 | 2~10번 바이트의 XOR |
| 12-13 | `55 AA` |

- 점검 중에는 조종 신호(중립)와 함께 매 주기 보냅니다.
- 차는 시동이 켜져 있거나, P단이 아니거나, 통신이 끊겼으면 거부합니다.
- ESC는 보드가 켜진 뒤 3초 중립(ESC 준비)이 끝나고 통신이 살아 있을 때만, 전진 15% 이하로만 돌립니다.

## 3. 차에서 노트북으로

### 3.1 상태 신호

추가한 신호입니다. 24바이트이고 50ms마다 보냅니다.

| 바이트 | 내용 |
| --- | --- |
| 0-1 | `A5 5A` |
| 2 | 순번 0~255 |
| 3 | 기어: 0 R, 1 P, 2 1단, 3 2단, 4 3단 |
| 4-5 | 상태 비트(아래 표) |
| 6 | 비트 0-1 와이퍼(0 끔, 1 간헐, 2 연속), 비트 2-7 최대 출력(2% 단위 + 1, 0은 보고 없음) |
| 7 | 실제 출력, -100~100(ESC 범위 %) |
| 8 | 조향, -100~100 |
| 9 | LCD 표정 번호 1~6, 로그인 문구 중이면 7 |
| 10-11 | 속도 cm/s(바퀴 속도 센서 없으면 0) |
| 12-13 | 앞 거리 cm(65535 없음) |
| 14-15 | 뒤 거리 cm(65535 측정 안 함 또는 범위 밖) |
| 16-17 | 배터리 mV(0 측정 안 함) |
| 18 | 비트 0-3 출력을 막고 있는 이유, 비트 4-5 전조등 모드 + 1, 비트 6 앞 초음파 장착, 비트 7 바퀴 속도 센서 장착 |
| 19-20 | 시동 후 주행 시간(초) |
| 21 | 2~20번 바이트의 XOR |
| 22-23 | `5A A5` |

상태 비트(4-5번 바이트): 0 시동, 1 브레이크등, 2 전조등, 3 상향등, 4 왼쪽, 5 오른쪽, 6 비상등, 7 후진등,
8 통신 끊김, 9 긴급 제동(2단계), 10 어린이 보호, 11 배터리 경고, 12 배터리 정지, 13 시간 경고,
14 시간 정지, 15 센서 이상. 10~12는 노트북 프로그램이 읽을 수 있게 자리만 있고, 이 차 코드는 보내지 않습니다
(그 센서가 없습니다). 1 브레이크등은 브레이크 페달이나 긴급 제동 때 켜집니다.

출력을 막고 있는 이유(18번 바이트 비트 0-3): 1 통신 끊김, 2 ESC 준비 중, 3 시동 꺼짐, 4 시간 정지, 5 P단,
6 후방 정지, 7 가속 페달 잠금(통신이나 시동이 켜진 뒤 가속 페달을 한 번 떼기 전까지), 8 가변저항 상한, 9 기어 상한,
10 앞 장애물(2단계), 11 앞 센서 이상(2단계). 최종 출력 상한은 모든 상한 중 가장 작은 값이고, 자동 기능은 상한을
낮추거나 브레이크를 걸 뿐 출력을 올리지 않습니다. 같은 값이면 이 목록에서 앞의 것을 보고합니다. 다만 앞 장애물은
가속 페달 잠금보다, 앞 센서 이상은 가변저항·기어 상한보다 먼저 봅니다(`drive.cpp`의 `CAPS` 순서).

### 3.2 콘솔 문장

상태 신호 사이에 `#`으로 시작하고 CR LF로 끝나는 짧은 문장을 보냅니다. 프로그램은 이를 진단 화면에 보여 줍니다.

| 문장 | 뜻 |
| --- | --- |
| `#RC-CAR <버전> front=<0/1> speed=<0/1>` | 켜질 때. 펌웨어 버전과 2단계 부품 장착 여부 |
| `#reset: <원인>` | 재시작 원인(전원, 리셋 버튼, 전압 저하, 워치독) |
| `#lcd: ...` | LCD 주소(0x27 또는 0x3F) 또는 없음 |
| `#vcc: <N> mV` | 보드 전원 전압 |
| `#test: on <부품> <세기>` / `off` / `refused <이유>` | 회로 점검 응답 |
| `#sense: pot= light= rear= front= pulses=` | 점검 중 200ms마다 센서 값(`-` 반사 없음, `x` 미장착) |

## 4. 차 펌웨어 코드 명세

코드 위치: `software/rc_car/`

10ms마다 한 번 도는 주 반복(`car.cpp`의 `service()`):

```mermaid
flowchart LR
    subgraph input["1. 입력"]
        direction TB
        a["wheel_link<br>14바이트 신호 찾기,<br>통신 끊김 판단"] --> b["입력 정리<br>페달 곡선, 조향 %,<br>버튼, 로그인 신호"] --> c["circuit_check<br>점검 신호면 점검 모드"] --> d["wheel_speed<br>바퀴 속도 (2단계)"]
    end
    subgraph act["2. 구동"]
        direction TB
        e["drive<br>시동, 기어, 출력 상한,<br>ESC와 조향 펄스"] --> f["sonar<br>뒤/앞 거리, 60ms마다"]
    end
    subgraph out["3. 부속과 보고"]
        direction TB
        g["accessories<br>조명, 깜빡이, 와이퍼,<br>부저 패턴"] --> h["buzzer, face<br>소리 끄기,<br>LCD 바뀐 글자 하나씩"] --> i["supply<br>보드 전압"] --> j["status_frame<br>50ms마다 상태 신호"]
    end
    input --> act --> out
    classDef part fill:#fdf0e1,stroke:#e8820c,color:#151a22
    class a,b,c,d,e,f,g,h,i,j part
    style input fill:#e8820c14,stroke:#e8820c
    style act fill:#e8820c14,stroke:#e8820c
    style out fill:#e8820c14,stroke:#e8820c
```

- 3이 끝나면 다음 10ms에 1부터 다시 합니다. `wheel_link`만 10ms를 기다리지 않고 매번 시리얼 버퍼를 비웁니다.
- 어느 단계도 기다리지 않습니다. 초음파는 핀 변화 인터럽트로, LCD는 한 번에 한 글자씩 써서 반복이 밀리지 않습니다.

`rc_car.ino`는 워치독을 켜고 `car.cpp`를 부릅니다. 반복이 멈추면 워치독이 보드를 재시작하고, 재시작 직후 ESC에
중립을 먼저 씁니다.

| 파일 | 역할 |
| --- | --- |
| `settings.h` | 핀, 장착 부품(`HAS_FRONT_SONAR`, `HAS_WHEEL_SPEED`), 모든 조정값 |
| `wheel_link` | 노트북 신호 3종 수신과 검사, 통신 끊김 판단 |
| `drive` | 시동, 기어, 상한, 페달 곡선, ESC 브레이크와 후진 순서, 앞 장애물 감속과 긴급 제동, 조향 |
| `accessories` | 조명, 와이퍼, 부저 패턴, 로그인 신호 반응 |
| `melody`, `buzzer` | 멜로디와 부저 소리(기본 `tone()`의 시간 지정 기능을 쓰지 않음) |
| `face` | 1602 I2C LCD 표정과 문구, I2C 멈춤 대비 |
| `sonar` | HC-SR04 거리 측정(핀 변화 인터럽트), 선 빠짐 감지 |
| `wheel_speed` | TCRT5000 속도(D2 인터럽트), 표시만 |
| `circuit_check` | 부품 하나씩 켜기, 센서 값 보고 |
| `console` | `#` 콘솔 문장 |
| `supply` | 배선 없이 내부 1.1V 기준으로 보드 전압 측정 |
| `status_frame` | 24바이트 상태 신호 |
| `period.h` | 밀리지 않는 일정 주기 판단 |

## 5. RC Cockpit 코드 명세

코드 위치: `software/WheelMonitor/`

| 폴더 | 역할 |
| --- | --- |
| `app/main.py` | 시작: 글꼴, 소리, 핸들, 얼굴 인식, QML 엔진 |
| `app/bridge.py` | 20ms마다 Cockpit을 돌리고 결과를 QML에 넘김 |
| `app/qml/` | 화면(주행, 차, 핸들, 연결, 진단, 기록, 카메라, 설정, 로그인) |
| `carlink/` | 화면 라이브러리와 무관한 핵심: 통신 규약, 통신 스레드, 상태 해석, 알림, 소리, 주행음, 기록, 다시보기, 사용자, 회로 점검 |
| `carcam/` | 2단계 카메라: 영상 받기, 설정, 녹화, 다시보기, Wi-Fi 연결 |
| `faceid/` | 웹캠 얼굴 인식 로그인 |
| `wheel/` | 핸들 입력(Windows, macOS, 데모용 키보드) |
| `tests/` | pytest 878개 |

## 6. 기능 흐름

### 6.1 운전 한 번의 흐름

```mermaid
sequenceDiagram
    autonumber
    participant W as T98 핸들
    box rgba(47,111,214,0.12) 노트북
        participant C as RC Cockpit
    end
    box rgba(232,130,12,0.12) 차
        participant U as 차 UNO
        participant M as ESC, 조향 서보
    end
    par 20ms마다
        W->>C: 조향, 페달, 버튼 13개, 방향 패드 (wheel/)
        C->>C: 로그인한 운전자면 핸들 값, 아니면 중립 (app/bridge.py)
        C->>U: 조종 신호 14바이트 (carlink/ 통신 스레드)
        U->>M: 기어와 상한을 적용한 펄스, D9와 D10 (wheel_link, drive)
    and 50ms마다
        U->>C: 상태 신호 24바이트 (status_frame)
        C->>C: 계기판, 차 그림, 경고, 주행음, 기록
    end
```

### 6.2 시동

```mermaid
sequenceDiagram
    autonumber
    actor D as 운전자
    box rgba(232,130,12,0.12) 차
        participant U as 차
    end
    box rgba(47,111,214,0.12) 노트북
        participant C as RC Cockpit
    end
    D->>U: P단에서 브레이크를 밟고 버튼 13
    U->>U: 올라가는 멜로디, 양쪽 깜빡이 한 번,<br>전조등 1초 밝게, LCD에 READY 2초
    U->>C: 상태 신호의 시동 비트 켜짐
    C->>C: 주행 화면이 준비 상태로
    D->>U: P단에서 버튼 13 (끄기)
    U->>U: 켜져 있던 전조등은 12초 뒤 1.5초에 걸쳐 꺼짐
```

### 6.3 기어와 출력

패들 한 번에 한 단씩 움직입니다. 괄호는 기어 비율(가변저항 최대 출력 중 쓰는 몫)입니다.

```mermaid
stateDiagram-v2
    direction LR
    R: R 후진 (60%)
    P: P 주차
    G1: 1단 (50%)
    G2: 2단 (71%)
    G3: 3단 (100%)
    R --> P: 정지와 브레이크
    P --> R: 정지와 브레이크
    P --> G1: 정지와 브레이크
    G1 --> P: 정지와 브레이크
    G1 --> G2
    G2 --> G1
    G2 --> G3
    G3 --> G2
    classDef hold fill:#eceef2,stroke:#8a94a3,color:#151a22
    classDef part fill:#fdf0e1,stroke:#e8820c,color:#151a22
    class P hold
    class R,G1,G2,G3 part
```

"정지"는 중립이 1.5초 이상 이어진 것입니다. 출력은 다음 순서로 정해집니다.

```mermaid
flowchart LR
    pot["가변저항<br>최대 출력 0~100%"] --> share["최대 출력 x 기어 비율"]
    gear["기어 비율"] --> share
    share --> cap
    other["다른 상한<br>통신 끊김, 시동, 주행 시간,<br>장애물, 센서 이상 등"] --> cap
    cap["출력 상한<br>가장 작은 값"] --> mul
    pedal["가속 페달<br>밟은 양 1/4마다 2배"] --> mul["페달 x 상한"]
    mul --> ramp["0.33초에 걸쳐 올림<br>줄일 때는 바로"] --> esc["ESC 펄스 D9"]
    classDef car fill:#e8820c,stroke:#b86506,color:#fff
    classDef part fill:#fdf0e1,stroke:#e8820c,color:#151a22
    class pot,gear,other,pedal,share,cap,mul,ramp part
    class esc car
```

- 상한마다 이유 코드가 있고, 가장 작은 상한의 코드가 상태 신호로 갑니다([3.1](#31-상태-신호)).
- 후진: R단에서 짧은 브레이크 -> 중립 -> 후진 순서로 ESC에 보냅니다. ESC가 두 번째 브레이크 신호를 후진으로
  받아들이는 동작에 맞춘 순서입니다.

### 6.4 앞 장애물

2단계 기능입니다(`HAS_FRONT_SONAR`). 전진 기어(1~3단)에서만 앞 초음파를 60ms마다 잽니다.

감속: 앞 거리에 비례해 출력 상한을 낮춥니다. 다른 상한과 같이 가장 작은 값이 적용되므로, 1단(50%)에서는
175cm부터 줄어듭니다.

| 앞 거리 | 250cm 이상 | 175cm | 100cm 이하 |
| --- | --- | --- | --- |
| 출력 상한 | 100% | 50% | 0% |

긴급 제동은 한 번만 겁니다.

```mermaid
stateDiagram-v2
    direction LR
    READY: 준비 (감속만)
    BRAKING: 제동 (브레이크 100%)
    HELD: 대기 (중립)
    [*] --> READY
    READY --> BRAKING: 다가감
    BRAKING --> HELD: 0.5초 뒤
    BRAKING --> READY: 풀림
    HELD --> READY: 풀림
    classDef brake fill:#d9363e,stroke:#a3242b,color:#fff
    classDef hold fill:#eceef2,stroke:#8a94a3,color:#151a22
    classDef part fill:#fdf0e1,stroke:#e8820c,color:#151a22
    class READY part
    class BRAKING brake
    class HELD hold
```

- 다가감: 100cm 안에서 새 측정값이 직전 값보다 3cm 이상 가깝습니다(약 50cm/s 이상).
- 풀림: 앞 거리가 100cm를 넘거나, 전진 기어(1~3단)가 아닙니다.
- 제동과 대기 중에는 브레이크등과 상태 신호의 긴급 제동 비트가 켜집니다.
- ESC가 전진했던 적이 없으면 제동하지 않습니다. 이때 음의 신호는 ESC에게 후진이기 때문입니다([6.3](#63-기어와-출력)).
- 앞 센서 이상: 앞 초음파가 5번 연속(약 0.3초) 응답하지 않으면 2·3단에서도 1단 상한(최대 출력 x 50%)까지만 냅니다.

### 6.5 로그인

```mermaid
sequenceDiagram
    autonumber
    actor D as 운전자
    box rgba(47,111,214,0.12) 노트북
        participant C as RC Cockpit
    end
    box rgba(232,130,12,0.12) 차
        participant U as 차
    end
    D->>C: 프로필 선택, PIN 또는 얼굴
    C->>C: 얼굴은 YuNet으로 찾고 SFace로 등록된 얼굴과 비교
    alt 로그인 성공
        C->>U: 로그인 신호 "환영" 3번
        U->>U: 환영 멜로디, LCD에 이름 (로마자 8글자)
        C->>U: 이후 조종 신호에 핸들 값
    else PIN 틀림, 잠김
        C->>U: 로그인 신호 "거부" 또는 "잠김" 3번
        U->>U: 짧은 삑 두 번
    end
```

- 게스트와 로그인 전에는 조종 신호가 중립이라 차가 움직이지 않습니다.
- 로그아웃과 사용자 전환은 주행 중이 아닐 때만 됩니다.

### 6.6 회로 점검

```mermaid
sequenceDiagram
    autonumber
    actor D as 사용자
    box rgba(47,111,214,0.12) 노트북
        participant C as RC Cockpit 진단 화면
    end
    box rgba(232,130,12,0.12) 차
        participant U as 차 (P단, 시동 꺼짐)
    end
    loop 부품마다
        C->>U: 점검 신호 (부품, 세기)
        U->>U: 그 부품만 켜기
        alt 조명, 부저, 서보, ESC, LCD
            C->>D: 동작하나요?
            D->>C: 예 또는 아니오
        else 가변저항, 조도 센서, 뒤 초음파
            U->>C: 콘솔 문장의 센서 값
            C->>C: 자동 판정
        end
    end
    C->>D: 안 되는 부품의 그림(핀 배선도, 프로토 쉴드, 접지띠)과 확인할 선
```

결과는 기록과 보고서 zip에 남습니다. 그림은 설계 사이트의 "1단계 점검"과 같은 그림입니다.

### 6.7 카메라

2단계 기능입니다. 조종(USB 또는 블루투스)과 영상(Wi-Fi)이 다른 길이라, 카메라가 끊겨도 운전에는 영향이 없습니다.

```mermaid
sequenceDiagram
    autonumber
    box rgba(47,111,214,0.12) 노트북
        participant C as RC Cockpit (carcam/)
    end
    box rgba(31,157,85,0.12) 2단계 카메라
        participant E as ESP32-CAM
    end
    box rgba(232,130,12,0.12) 차
        participant U as 차
    end
    E->>E: 켜지면 Wi-Fi RC-CAM 열기 (192.168.4.1)
    C->>E: 카메라 화면에서 RC-CAM Wi-Fi에 연결
    C->>E: 포트 81의 /stream 요청
    E-->>C: MJPEG 영상 (화면, 녹화, 사진)
    C->>E: 포트 80의 /control 설정, /status 상태
    opt 주차 중 등록된 사람이 카메라 앞에
        C->>U: 로그인 신호 "인사" (로그인은 아님)
    end
```

### 6.8 안전 동작
| 상황 | 동작 |
| --- | --- |
| 조종 신호 300ms 없음 | 출력 0, 비상등, 빠른 삑 |
| 반복이 멈춤 | 워치독 재시작, ESC 중립부터 |
| LCD 통신 멈춤 | LCD만 끄고 주행 유지 |
| 뒤 초음파 선 빠짐 | 센서 이상 비트, 후진은 막지 않음 |
| 앞 250cm 안 물체(2단계) | 출력 상한을 거리에 맞춰 낮춤, 100cm에서 0 |
| 앞 100cm 안에서 계속 다가감(2단계) | 브레이크 0.5초 한 번, 이후 중립 |
| 앞 초음파 응답 없음(2단계) | 1단 상한까지만 |
| 주행 8분 / 10분 | 경고 / 정지 |
| 급제동 후 정지 | 비상등 자동 켜짐 |
