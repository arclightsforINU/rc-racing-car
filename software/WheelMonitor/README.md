# RC Cockpit (WheelMonitor)

![RC Cockpit, Drive screen](docs/drive.png)

The laptop program of the RC car: it reads a Thrustmaster T98 Ferrari 296 GTB wheel, sends its
inputs to the car's Arduino UNO over serial, and shows what the car reports back as a car-style
instrument cluster. It runs the same on Windows 10/11 and macOS.

## 한국어

RC카의 노트북 조종 프로그램입니다. Thrustmaster T98 Ferrari 296 GTB 휠 값을 읽어 차의 Arduino UNO로 보내고, 차가
돌려보내는 상태를 실제 차 계기판처럼 보여 줍니다. 원본 WheelMonitor(Jinseong Lee, WCL, INU)의 핸들 읽기 부분을
이어받아 화면과 기능을 새로 만들었고, Windows 10/11과 macOS에서 같게 동작합니다. 폴더별 역할은
[RC Cockpit 코드 명세](../../docs/PROTOCOL-AND-FLOW.md#5-rc-cockpit-코드-명세), 통신 형식은 [노트북에서 차로](../../docs/PROTOCOL-AND-FLOW.md#2-노트북에서-차로)와
[차에서 노트북으로](../../docs/PROTOCOL-AND-FLOW.md#3-차에서-노트북으로), 로그인, 회로 점검, 카메라의 흐름은 [기능 흐름](../../docs/PROTOCOL-AND-FLOW.md#6-기능-흐름)에 있습니다.

### 구조

```mermaid
flowchart LR
    t98["T98 핸들"] --> wheel["wheel/<br>핸들 읽기<br>Windows winmm, macOS IOKit"]
    webcam["웹캠"] --> faceid["faceid/<br>얼굴 로그인<br>YuNet, SFace"]
    wheel --> bridge["app/bridge.py<br>20ms마다 Cockpit 실행"]
    faceid --> bridge
    bridge <--> qml["app/qml/<br>화면 (Qt Quick)"]
    bridge <--> carlink["carlink/<br>통신 스레드, 상태 해석,<br>알림, 소리, 기록, 회로 점검"]
    carlink <-->|"USB 또는 블루투스 시리얼"| car["차 UNO"]
    cam["ESP32-CAM"] -->|"Wi-Fi 영상"| carcam["carcam/<br>영상, 녹화, 설정"] --> bridge
    classDef car fill:#e8820c,stroke:#b86506,color:#fff
    classDef input fill:#8a94a3,stroke:#5b6472,color:#fff
    classDef pc fill:#e6eefb,stroke:#2f6fd6,color:#151a22
    classDef s2 fill:#e3f4ea,stroke:#1f9d55,color:#151a22
    classDef stage2 fill:#1f9d55,stroke:#15703c,color:#fff
    class t98,webcam input
    class wheel,faceid,bridge,qml,carlink pc
    class carcam s2
    class car car
    class cam stage2
```

`carlink/`, `carcam/`, `faceid/`, `wheel/`은 화면 라이브러리(Qt)를 쓰지 않아, 화면 없이 pytest로 시험합니다.

### 화면

- 주행: 출력 계기판(최대 출력까지의 눈금), 차 그림(바퀴 방향, 조명, 후방 거리), 페달, 기어, 남은 시간, 이번 주행, 경고등
- 차: 조명, 센서, 출력 상한, 주행 시간
- 핸들: T98 입력 시험(조향, 페달, 버튼 13개와 각 버튼의 차 기능)
- 연결: 출발 전 점검, 포트 선택
- 진단: 부품별 자가 점검, 차 콘솔 문장, 통신 품질, 회로 점검, 보고서 내보내기
- 기록: 주행 기록 다시보기
- 카메라(2단계): 영상, 녹화, 사진, 카메라 설정
- 로그인과 설정: 프로필, PIN, 얼굴 인식, 소리, 관리자 설정

### 기술 스택

| 분야 | 사용한 것 |
| --- | --- |
| 언어, 화면 | Python 3.12, PySide6(Qt 6), QML(Qt Quick) |
| 차 통신 | `pyserial`, 직접 정의한 14바이트, 24바이트 신호 |
| 핸들 | macOS IOKit HID(ctypes), Windows winmm 조이스틱 API, 예비로 `pygame-ce`(SDL) |
| 얼굴 인식 | OpenCV YuNet(얼굴 찾기), SFace(얼굴 비교) ONNX 모델 |
| 카메라 | MJPEG over HTTP 수신, 녹화와 다시보기 |
| 소리 | `pygame-ce` 재생, `numpy` 합성(시작음, 전기차, 엔진 주행음), Kenney 효과음(CC0), macOS `say` 안내 음성 |
| 글꼴, 아이콘 | Pretendard, JetBrains Mono, Lucide, Tabler, Material Design Icons |
| 빌드, 테스트 | PyInstaller, `uv`, pytest(878개, 모든 화면을 QML 경고 없이 그리는지 포함) |

### 실행과 빌드

- 소스에서: [uv](https://docs.astral.sh/uv/)를 설치한 뒤 Windows는 `run_windows.bat`, macOS는 `run_mac.command`를 실행합니다.
  데모는 `run_demo_windows.bat`, `run_demo_mac.command`입니다.
- 테스트: `uv run --python 3.12 --with-requirements requirements-dev.txt python -m pytest -q`
- 빌드: `python tools/build_car_sim.py` 다음 `uv run --python 3.12 --with-requirements requirements.txt --with pyinstaller pyinstaller RCCockpit.spec`.
  `dist/`에 본 프로그램과 데모가 함께 만들어집니다(Windows용은 Windows에서, macOS용은 macOS에서).

### 사용법 요약

- 실행: T98을 PC 모드(초록 LED)로 바꾼 뒤 윈도우는 `run_windows.bat`, 맥은 `run_mac.command`를 더블클릭합니다 (uv 필요).
- 데모: 차와 핸들 없이 `run_demo_windows.bat`, `run_demo_mac.command`(또는 `RCCockpitDemo.exe`)를 실행합니다. 실제 차 코드를 컴퓨터에서 돌리는 가상 차와 키보드로 모든 기능을 볼 수 있습니다. 연결 화면에서 `RC car (simulated)` 포트로 연결하고, F1을 누르면 키 안내가 나옵니다. 계정과 기록은 `~/WheelMonitor-demo`에 따로 저장됩니다.
- 핸들 버튼 9, 10은 이전, 다음 페이지, 11은 알림 닫기, 12는 음소거(주행음과 터치음만, 경고음은 울림)입니다.
- 첫 실행 때 설정 마법사에서 관리자 프로필(이름, 색, PIN)을 만듭니다. 이후에는 프로필을 고르고 PIN이나 얼굴로 로그인해야 차가 움직입니다. 게스트는 보기만 됩니다.
- 관리자는 설정의 계정 화면에서 "모든 사용자 삭제"로 관리자까지 모든 프로필, PIN, 얼굴을 지우고 첫 실행 화면으로 돌아갈 수 있습니다(차가 주행 중이 아닐 때만).
- 얼굴 등록은 정면, 왼쪽, 오른쪽 3단계이고 단계마다 안내 음성이 한 번씩 나옵니다.
- 실행 스크립트가 얼굴 인식 모델을 확인하고 없으면 내려받습니다(처음 한 번 인터넷 필요). 조명이 나쁘거나 카메라가 없으면 PIN을 쓰면 됩니다.
- 주행 화면 계기판 아래에 차의 가변저항이 정한 최대 출력이 뜹니다("최대 출력 60%"). 가변저항은 배터리와 모터가 낼 수 있는 전체 출력의 0~100%를 2% 단위로 정하고, 기어마다 그중 일부를 씁니다(후진 60, 1단 50, 2단 71, 3단 100%). 기어가 다 쓰지 않으면 "최대 출력 60% · 기어 42%"처럼 함께 뜹니다. 계기판 눈금은 최대 출력까지로 바뀝니다. 차에 2026.12.08.2 이후 스케치가 올라가 있어야 하고, 그 전 스케치와 다시보기에서는 기어 상한만 뜹니다.
- 주행 화면 오른쪽은 왼쪽과 짝을 이룹니다. 출력 계기판과 같은 호의 남은 시간 계기(시동이 켜진 동안 안쪽 막대 위로 빛이 흐름), 페달 줄 높이의 후방 거리 줄과 통신 줄(차 상태 신호가 초당 몇 번 오는지, 정상 20 Hz), 기어 표시 높이의 이번 주행 요약입니다.
- 핸들 버튼 7은 주행 화면과 핸들 화면을 오가고, 버튼 8은 주행 화면 오른쪽 정보(남은 시간, 이번 주행, 주변 거리)를 넘기며, 버튼 6은 경적입니다(차 부저와 노트북에서 함께 울림). F11은 전체 화면입니다.
- HC-06(블루투스)은 공장 속도 9600을 `AT+BAUD8`로 115200으로 바꿔야 합니다. 페어링 PIN은 1234이고, 포트는 송신(Outgoing) 포트(맥은 `/dev/cu.HC-06`)를 고릅니다. 자세한 순서는 영어 본문의 "HC-06 setup"을 보세요. 통신 속도는 115200으로 고정입니다.
- 연결할 때마다 `~/WheelMonitor/logs/`에 주행 기록이 남고, 기록 화면에서 다시 볼 수 있습니다.
- 프로그램을 켜면 약 3.7초의 시작음이 한 번 납니다. 설정 > 소리에서 주행음(전기 / 부드러운 전기 / 엔진 / 끔)을 고를 수 있고(기본은 포르쉐 미션 R을 본뜬 전기 모터음, 속도에 따라 음이 끊김 없이 올라감. 부드러운 전기는 같은 소리에서 높은 배음과 기어 소리를 줄이고 크기는 같게 맞춘 것), 후진 주차 경고음은 주행 화면의 거리 구간(100-61 cm 느린 삑, 60-31 cm 빠른 삑, 30 cm 이하 연속음)과 같습니다.
- 로그인, PIN 틀림, 잠김, 게스트, 로그아웃마다 노트북 소리가 나고, 차가 연결되어 있으면 차 부저 멜로디와 LCD 문구(이름 포함)도 나옵니다.
- 2단계 카메라를 켜면 카메라 화면에서 영상, 녹화, 사진, 카메라 설정을 다룹니다. 주차 중 등록된 사람이 차 앞에 서면 차가 인사합니다(로그인은 아님).
- 차 혼자 하는 동작: 시동을 켜면 올라가는 멜로디, 양쪽 깜빡이 한 번, 전조등이 1초 동안 상향 밝기까지 올라갔다가 제 밝기로 내려오고 LCD에 READY가 2초 나옵니다. 시동을 끄면 같은 멜로디가 내려가고, 켜져 있던 전조등은 12초 동안 하향 밝기로 남았다가 1.5초에 걸쳐 꺼집니다. 브레이크를 70% 넘게 밟으면 브레이크등이 초당 4번 깜빡이고, 그렇게 달리던 차가 서면 가속 페달을 10% 넘게 밟거나 비상등 버튼을 누를 때까지 비상등이 켜집니다. 로그아웃 깜빡임은 P단에서만 합니다. 시간과 밝기는 `software/rc_car/settings.h`에 있습니다.
- 진단 화면의 "회로 점검"은 차를 P단·시동 끈 상태로 두고 부품을 하나씩 켜 보며 되는지 묻습니다(센서는 값으로 자동 판정). 안 되는 부품은 확인할 핀, 선, 부품을 설계 페이지 그림과 함께 보여 줍니다.
- 문제가 생기면 진단 화면의 점검 목록이 어디를 확인할지 알려 줍니다. "보고서 내보내기"로 만든 zip 파일을 보내면 원인을 찾기 쉽습니다.

## English

### What it does

- Drive: instrument cluster with a top-down twin of the car (steered wheels, lamps, rear sonar
  arcs), power meter whose scale runs to the max output the car's potentiometer sets (0-100 % of the full ESC
  range, shown under it with the gear's share where the gear uses less; reported from sketch 2026.12.08.2,
  taken as 100 % with the gear cap alone before that and in replays) and what limits the output, the pedals, gear strip; mirrored on the right, the run-time meter
  (8 min warning, 10 min stop) on the same arc, the rear distance and link lines level with the pedals, and this
  trip level with the gears; ISO 2575 telltales, a hint line, and a park-assist layout in R.
- Car: every lamp, sensor, limit, run time, the current and the last trip.
- Wheel: input test of the T98 (steering, pedals, 13 buttons with their car functions, D-pad).
  Wheel button 7 switches between Drive and Wheel, button 8 cycles the Drive screen's info view
  (time left, this trip, distances around the car); button 6 is the horn (the car's buzzer and the laptop).
  Buttons 9 and 10 step to the previous and next page, 11 closes the alert on the banner, and 12 mutes the
  drive and touch sounds (alerts, signals, the rear distance tones and the horn still sound; the status bar
  says Muted).
- Connect: pre-drive checklist (Ready to drive / Not ready with reasons, and how many self-check rows need
  a look), serial port, send interval. The serial speed is fixed at 115200, the car's `SERIAL_BAUD`.
- Diagnostics: a self-check row for every part (wheel, port, link, car, LCD, both sonars, wheel
  speed sensor, camera, face sign-in, sound, log) saying what to check when one fails; parts a
  stage 1 car does not have are shown as not fitted, not as faults. The car's console lines
  (sketch version, fitted parts, reset cause, LCD, sonar faults), link quality, frame rates,
  sequence gaps, checksum rejects, live TX/RX hex, status bits and 30 s charts. "Export report"
  writes `~/WheelMonitor/reports/report-*.zip` (program log, settings, the newest run logs and a
  snapshot of the self-check; never the accounts file).
- Circuit check (Diagnostics): like a scan tool's actuation test. With the car parked (P, ignition off) the
  program commands one stage 1 part at a time (lamps, buzzer, steering servo, wiper, LCD, then the motor with
  the wheels lifted) and asks whether it works; the pot, light sensor and rear sonar are judged from the car's
  readings while you turn, cover or point at them. A part that fails shows what to check: the text, wiring path
  and drawings of the design page's "1단계 점검" card (exported from `design/src/check.js`, Korean and English).
  Results are written to the program log and the report zip (`circuit-check.txt`). Leaving the page ends the check.
- The car on its own (`software/rc_car/settings.h` holds the times and levels): at ignition on, a rising
  melody plays, both turn lamps blink once, the headlights rise to high beam over 1 s and settle to their mode's
  level, and the LCD shows READY for 2 s; at ignition off the same melody plays falling and headlights that were on stay at low beam for 12 s, then fade out over 1.5 s.
  Headlights need the ignition otherwise. A brake pedal beyond 70% flashes the brake light at 4 Hz; when such
  a brake stops a moving car the hazard lamps come on until the accelerator passes 10% or the hazard button is
  pressed. The horn is a steady 1 kHz tone while button 6 is held. The sign-out blink happens only in P.
- Logs: every connection is recorded to `~/WheelMonitor/logs/run_*.csv` (an admin can choose another
  folder in Settings, Run logs; runs already recorded stay where they are); a run can be replayed
  through the same screens (play, seek, 0.5-4x) or reviewed as a chart and trip summary.
- Camera (stage 2, off by default): the ESP32-CAM's picture full size with the gear, one value and
  the distances that matter over it; in R the rear distance is shown large. Settings (resolution,
  quality, brightness, flash, mirror, flip) open on demand; a button takes a photo to
  `~/WheelMonitor/photos/`. While the car is connected the video is recorded next to the run log
  (`run_*.avi` and `run_*.frames.csv`) and a replay shows it. The camera is its own Wi-Fi network
  (RC-CAM, password rccar1234, address 192.168.4.1); a button joins it with the system's tools, which
  takes the laptop off its current network. Turn the camera on in the Camera page.
- Alerts: one table of conditions (link, wheel, car warnings) with ISO 2575 levels, sounds
  (ISO 15006 frequency range), a notification history and alert cards.
- Accounts: the first start runs a setup wizard that creates the admin profile. After that each
  start shows profile selection; a profile signs in with a 4-6 digit PIN (on screen or with the
  wheel: D-pad moves, right paddle presses, left paddle deletes) or with webcam face sign-in.
  Guests and signed-out users can watch but the car receives neutral controls, so it does not
  move. Admins configure: they choose the port and link settings, the wheel and the camera, and add,
  remove and edit users in Settings. Remove all users there deletes every profile, admins included,
  with its PIN and faces, and the program returns to the first-start wizard. Everyone, drivers and guests too, connects the configured port
  and changes personal settings (volume, drive sound, language, theme, fullscreen). The profile menu
  switches to another profile or signs out in one step, but only while the car is not driving (in P,
  ignition off, not connected or not answering). Whatever a button or the D-pad holds when a
  session starts stays unsent until it is released, so a paddle used to confirm the PIN does not
  shift the car.
- Sign-in sounds and the car's greeting: signing in, a wrong PIN or face, a PIN lockout, a guest
  and signing out each play a sound on the laptop and, while the car answers, a melody on the
  car's buzzer with a message and the user's name on its LCD (Hangul names are romanised). A car
  that connects later hears the current session. With the camera on and the car parked, an
  enrolled person recognised in front of the car is greeted (melody, LCD, welcome lights); a
  greeting never signs anyone in.
- Settings: Korean / English, dark / light / follow the headlights, volumes, the drive sound (electric,
  engine or off), touch sounds,
  fullscreen (F11), wheel choice, connection defaults, camera and camera greeting. Changes apply
  and save immediately.
- The program writes its own log to `~/WheelMonitor/app.log` (rotated at 1 MB, two old files
  kept), including errors from the screens and from background threads.

### Sounds

Every cue except the touch feedback is synthesised by `carlink/sounds/generate_sounds.py` (numpy
only, deterministic) and shares one tuning (D major pentatonic), one bell timbre and one reverb, so
the program sounds like one device. The drive sound is made while it plays (`carlink/drive_voice.py`). The character is restrained: soft attacks, long decays, no
fanfares. Run the script to rewrite the WAV files and print each file's length, peak and loudness.

- Start-up: about 3.7 s, played once when the first window opens (a warm low chord swells in, a slow
  rise, a soft bell and shimmer, a long tail). It follows the master volume; the touch-sound switch
  does not mute it.
- Ignition on: a short "ready" chime, plus the drive sound's start sound. Ignition off: a falling
  power-down chime, plus its stop sound.
- Drive sound (Settings > Sound): Electric (the default), Soft electric, Engine or Off (chimes only). The car reports no
  speed, so the revs come from a virtual drivetrain: road speed follows the output at the pull of the
  gear, and pressing harder lifts the revs ahead of the speed, makes the sound louder and adds grit.
  - Electric is modelled on the Porsche Mission R, an electric GT racer whose sound is its drivetrain:
    the motor's whine rises with the road speed in one long sweep whatever the gear, the straight-cut
    gears whine and rattle more under load, a low body comes in with the throttle, and wind grows with
    the speed. Lifting off, the whine falls with the speed; standing, the motor only hums.
  - Soft electric is the same drivetrain with the upper partials turned down (the motor's third and
    fifth orders, the gear whine and the throttle's grit), at the same loudness.
  - Engine is a real recording (below) read faster or slower: the revs follow the gear's ratio, so first
    revs up quickly and third slowly, an upshift drops the revs and a downshift raises them, and a gear
    change dips the throttle briefly. The start sound cranks and catches; the stop sound runs down.
  - Both are made block by block (40 ms) and streamed to one reserved mixer channel from their own
    thread, so the pitch moves without steps (pygame cannot change a playing sound's pitch). A change of
    revs is heard within 80 ms; switching the setting crossfades at once, also while driving. The level
    slider scales the drive sound, which is -22 LUFS at full revs and throttle.
- Gears and signals: a soft click on every gear change and a reverse chime on entering R; the turn
  signal alternates a tick and a tock on every flash; the horn is a held tone.
- Alerts: a caution chime and a warning alert. Sign-in, wrong PIN, lockout, greeting and sign-out each
  have a laptop sound that matches the mood of the car's buzzer melody of the same name, not its notes.
- Rear parking beeps follow the distance zones the Drive screen draws (`Zones.qml`): 100-61 cm slow
  beeps, 60-31 cm fast beeps, 30 cm and closer a continuous tone. A test compares the numbers in
  `Zones.qml` and `carlink/sound.py`.
- Levels: each sound is scaled to its group's loudness (alarms -15, cues -18, swells -20, the drive
  sound -22, small mechanical sounds -26 LUFS) using a simple LUFS approximation (BS.1770 K-weighting,
  100 ms gated blocks), with every peak under -1 dBFS. The touch sounds in `carlink/sounds/ui` are
  Kenney's files levelled to -20 LUFS and played at 45 % of the master volume, under every other sound.

### Face sign-in

Detection is OpenCV YuNet and recognition OpenCV SFace (LFW accuracy 0.994), both run locally.
Enrolment looks straight, then turns a little left and right, with spoken guidance (one phrase at a
time, once per step); each turn is measured from where that person looks straight, so the camera's
height and angle do not matter. There is no up or down step: the five detector landmarks read a head
tilt at a fraction of its size (30 degrees down read as about 6 on the Pointing'04 head-pose images). Sign-in takes a straight-on face as soon as several frames agree on one user; a face that
matches no one, or two users alike, is refused. There is no liveness check, so a good photo of an
enrolled user could sign in. Only 128-number face templates
are stored in `~/WheelMonitor/users.json` (mode 0600), never images. Poor light or no camera:
use the PIN. On macOS the terminal (or the app) needs camera permission.

### Running

Switch the T98 to PC mode first: hold `MODE` about five seconds, choose the green PC mode with
the D-pad while the LED flashes, release, unplug and replug the USB cable, and check that the LED
is green.

From source, with [uv](https://docs.astral.sh/uv/) installed:

- Windows: double-click `run_windows.bat`
- macOS: double-click `run_mac.command`

Both first run `tools/fetch_face_models.py`, which checks the face models (not in git) against
pinned SHA-256 hashes and downloads any that are missing, then `app/main.py`, each through
`uv run --python 3.12 --with-requirements requirements.txt python`. Offline and without the models
the program still starts and face sign-in says the models are missing; the PIN works.

A Windows build without Python: `python tools/build_car_sim.py`, then `uv run --python 3.12
--with-requirements requirements.txt --with pyinstaller pyinstaller RCCockpit.spec` makes
`dist/RCCockpit/RCCockpit.exe` and the demo build `dist/RCCockpitDemo/RCCockpitDemo.exe`. If SmartScreen
warns, choose More info, Run anyway (the build is not code-signed).

On Windows the wheel may be listed as `Microsoft PC-joystick driver`. On macOS the wheel is read
through IOKit and needs Input Monitoring permission for the terminal or the app.

### Demo build (no car, no wheel)

`run_demo_mac.command` / `run_demo_windows.bat` (or `RCCockpitDemo.exe`) start the program with a
simulated car and the keyboard as the wheel. The simulated car is the car's own code (`software/rc_car`)
compiled for the computer by `tools/build_car_sim.py` against the Arduino stand-ins of
`software/rc_car_tests`, in a small world (`software/rc_car_sim/sim.cpp`): the ESC moves the car, the rear
sonar sees an obstacle behind it, and the pot, the light sensor and the supply read fixed or keyed values.
It boots, arms the ESC, answers frames, prints console lines and takes the circuit check's commands as
the UNO would. What only the real car shows (its lamps, LCD and buzzer) cannot be seen or heard, so the
check's yes/no questions are answered without looking; the stage 2 parts are not fitted. Connect to the port
`RC car (simulated)`. The demo keeps its own folder, `~/WheelMonitor-demo`, so its accounts and run logs
never mix with the real program's. F1 shows the keys:

| Keys | Action | Keys | Action |
|---|---|---|---|
| W / Up | accelerator | L | headlights |
| S / Down | brake | K | high beam (held) |
| A / Left, D / Right | steering | [ / ] | left / right signal |
| Q / E | gear down / up | F, P, H | hazard, wiper, horn |
| I (brake held) | ignition | V, N | Drive/Wheel screen, next drive info |
| - / = | pot down / up | , / . | previous / next page |
| T | day / night (light sensor) | X, M | close alert, mute |
| Z / C | obstacle behind closer / farther | | |

Keys work with the Korean input source too, and not while a text field has the focus.

### Faults and what the program says

The program knows how the car is reached (a USB cable or a Bluetooth port) before the car answers, and
words every link fault for that stage: a missing USB port points at the cable and the UNO power, a missing
Bluetooth port at the HC-06 power and pairing. It tells apart a port that is gone (`ENOENT`, `ENXIO`),
a port another program holds (`EBUSY`, `EACCES`; the port is opened with an exclusive lock, so a second
pyserial-based program gets "busy"), bytes that arrive without a valid status frame (wrong sketch or
wrong speed; over Bluetooth: the HC-06 is still at its factory 9600) and nothing arriving at all. Other
faults it names: status frames that arrive while the car reports that it receives no controls, a car that
restarts while driving (status numbers begin again together with its `#RC-CAR` banner; a banner alone
is only the car's link coming back), a sketch whose version differs from the one the program was built for
(`EXPECTED_SKETCH_VERSION` in `carlink/protocol.py`, compared with `rc_car/settings.h` by a test), a sonar
fault by gear (R = rear, 1-3 = front), a wheel speed of 0 under output or a speed without output, and the
logic supply (`#vcc`, measured by the car against its +/-10 % reference, so only large drops are flagged).
Raised and cleared alerts and port errors are written to `~/WheelMonitor/app.log`.

### HC-06 setup (stage 2)

Wiring: HC-06 TXD to UNO D0 (RX), HC-06 RXD to UNO D1 (TX) through a divider to about 3.3 V. For USB (stage 1)
or an upload, take the HC-06 off D0/D1: it shares the UNO's USB serial line.

1. Pair. Power the HC-06 (its LED blinks about five times a second while unpaired), open the system's
   Bluetooth settings, add `HC-06`, PIN `1234` (the usual factory PIN; change it only with `AT+PINxxxx`).
   The LED stays on once connected.
2. Set the speed to 115200. The car's sketch and this program use 115200 and an HC-06 leaves the factory at
   9600, so until it is changed the Connect screen and Diagnostics say "HC-06 speed is not 115200
   (factory 9600)". The module takes AT commands only while it is not connected to a phone or laptop.
   Connect it to a USB-serial adapter (or a UNO running a pass-through sketch) at 9600 baud, open a serial
   terminal with "No line ending", upper case, and send:
   - `AT` answers `OK`.
   - `AT+VERSION` tells the firmware: `linvorV1.8` or `hc01.comV2.0`. Both take `AT+BAUD8`, which answers
     `OK115200` (codes: 1 1200, 2 2400, 3 4800, 4 9600, 5 19200, 6 38400, 7 57600, 8 115200, 9 230400).
     Wait about a second between commands. The speed cannot be read back and there is no hardware reset,
     so after `AT+BAUD8` reopen the terminal at 115200.
   - Some modules sold as HC-06 carry HC-05 style firmware: `AT+UART=115200,0,0` followed by CR LF. That
     syntax comes from the HC-05 manual and one reader report for the HC-06, not from an HC-06 datasheet;
     try it only if `AT+BAUD8` is refused.
3. Pick the right port. Pairing creates two virtual ports.
   - Windows: Settings, Bluetooth & devices, More Bluetooth settings, COM Ports tab. Use the Outgoing
     port of the HC-06 entry. The Incoming port has no device address (the program marks it "Not the car").
   - macOS: use `/dev/cu.HC-06` (the module's name). `/dev/cu.Bluetooth-Incoming-Port` is not the car
     (marked "Not the car" in the list).
4. Connect. If bytes arrive but no status frame does, the speed is still wrong; if nothing arrives, check
   power, the LED and the pairing.

Sources: Martyn Currey, "The Complete Guide To The HC-06" (https://www.martyncurrey.com/?p=12932): firmware
strings, `AT+BAUDx` table, no line ending, factory 9600 and PIN 1234, LED behaviour, AT only while
unpaired; the Linvor HC-06 firmware's AT command list as reproduced there. The `AT+UART` variant: HC-05
user instructional manual.

### Layout

```text
app/main.py            start-up: fonts, audio, wheel, face service, QML engine (run(Edition))
app/demo.py            the demo build: simulated car, keyboard wheel and its key map
app/bridge.py          Qt bridge: runs the Cockpit every 20 ms and hands QML plain maps
app/qml/               Main.qml, shell/ (status bar, rail, alerts, dialogs), screens/, auth/,
                       components/ (design system), DESIGN.md (UI rules)
app/strings/           Korean and English text, one module per area
carcam/                stage 2 camera without a toolkit: MJPEG stream service, controls, recording,
                       replay of the recording, Wi-Fi join
carlink/               toolkit-free core: protocol, link thread, cockpit, alerts, sound, drive_voice, log,
                       replay, trip, settings, users, views, circuit (the circuit check's steps and verdicts),
                       circuit_data (the design page's cards; circuit_data/ is written by
                       design/scripts/export_circuits.py, run by design/scripts/build.sh),
                       sim_car (the demo's simulated car; car_sim/ is written by tools/build_car_sim.py),
                       paths (the data folder)
wheel/                 wheel input: Windows winmm, macOS IOKit (SDL fallback), keyboard (demo build)
faceid/                webcam face sign-in: engine, flows, camera, service; models/ (fetched)
tools/                 screenshots.py (renders every page with a scripted car), icons.py,
                       make_shadow.py, fetch_face_models.py, build_car_sim.py
tests/                 pytest: core, protocol, sound, faceid, camera, and every page without QML warnings
```

Tests: `uv run --python 3.12 --with-requirements requirements-dev.txt python -m pytest -q`.

### Serial frames

PC to car, every 20 ms, 14 bytes: `AA 55 | steering | brake | accel | buttons | dpad | 55 AA`
(u16 little-endian; brake and accel 0 = released; button n is bit n-1; dpad in hundredths of a
degree, 65535 centred). Car to PC, every 50 ms, 24 bytes: see `carlink/protocol.py` and
`../rc_car/status_frame.h`. Byte 18 carries what limits the output (bits 0-3), the headlight
mode + 1 (bits 4-5; 0 means "not reported"), and the fitted stage 2 parts (bit 6 front sonar,
bit 7 wheel speed sensor).

PC to car on a sign-in event, 14 bytes, sent three times after control frames:
`AA 56 | seq << 4 | cue | name (8 ASCII bytes, 0-padded) | XOR of bytes 2-10 | 55 AA`, cue 1
welcome, 2 denied, 3 locked, 4 goodbye, 5 greet. The car plays a cue when its seq differs from
the last one it accepted. Car to PC between frames: console lines `#text` + CR LF.

PC to car for the circuit check, 14 bytes on every link tick next to the (neutral) control frames while a check
runs: `AA 57 | part | level 0..100 | 7 zero bytes | XOR of bytes 2-10 | 55 AA` (part: `TestPart` in
`carlink/protocol.py` and `../rc_car/car_types.h`). The car answers with console lines `#test: on <part number>
<level>`, `#test: refused ignition|gear|link`, `#test: off` and every 200 ms `#sense: pot=<0-1023> light=<0-1023>
rear=<cm|-> front=<cm|-|x> pulses=<n|x>` (`-` no echo, `x` not fitted). These lines are kept out of the console view.

### Third-party assets

Pretendard and JetBrains Mono (SIL OFL 1.1), Lucide icons (ISC), Tabler Icons (MIT), Material
Design Icons (Apache-2.0), Kenney Interface Sounds (CC0), OpenCV YuNet (MIT) and SFace
(Apache-2.0). Licence texts sit next to each asset. The engine sound is built from "racing car engine
sound loops" by domasx2 (OpenGameArt, CC0; cut from a public-domain pdsounds.org recording),
`carlink/sounds/recordings/engine.wav`. The spoken enrolment guidance is made with the macOS voices
Yuna and Samantha (`carlink/sounds/generate_voice.py`), whose licence allows personal, non-commercial use.

---

Copyright (c) 2026 Jinseong Lee, WCL, INU. MIT License (see LICENSE).
