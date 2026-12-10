# rc_car: 차 펌웨어 (Arduino UNO)

노트북에서 오는 조종 신호로 ESC, 조향 서보, 조명, 와이퍼, 부저, LCD를 움직이고, 50ms마다 차 상태를 노트북으로
돌려보내는 펌웨어입니다. C++(Arduino 프레임워크)로 썼고, 반복 한 번이 10ms이며 어디서도 기다리지 않습니다.

- 핀, 장착 부품, 모든 조정값: `settings.h`
- 파일별 역할과 반복 순서: [차 펌웨어 코드 명세](../../docs/PROTOCOL-AND-FLOW.md#4-차-펌웨어-코드-명세)
- 받는 신호: [노트북에서 차로](../../docs/PROTOCOL-AND-FLOW.md#2-노트북에서-차로), 보내는 신호: [차에서 노트북으로](../../docs/PROTOCOL-AND-FLOW.md#3-차에서-노트북으로)
- 고장 때 동작: [안전 동작](../../docs/PROTOCOL-AND-FLOW.md#68-안전-동작)
- 올리는 방법: [software/README.md](../README.md)의 "차 펌웨어 올리기"

## 기술 스택

- C++, Arduino AVR 코어 1.8.8, 라이브러리 `Servo`(ESC, 조향, 와이퍼), `Wire`와 `LiquidCrystal_I2C`(LCD)
- AVR 워치독(멈춘 반복 재시작), 핀 변화 인터럽트(초음파), 외부 인터럽트 INT0(바퀴 속도)
- 시험: `../rc_car_tests/run.sh`(PC에서 컴파일, 164개), 시뮬레이터: `../rc_car_sim/`

## 1단계에서 바꿀 수 있는 값

| 값 | 위치 | 지금 |
| --- | --- | --- |
| 조향 가운데, 범위, 방향 | `STEER_CENTER_US`, `STEER_RANGE_US`, `STEER_REVERSE` | 1500us, 750us, 반전(2026-12-09 실차에서 맞춤) |
| 자동 전조등 켜짐, 꺼짐 | `AUTO_LIGHT_ON_BELOW`, `AUTO_LIGHT_OFF_ABOVE` | 800, 850(실차에서 잰 값. 실내 840~945, 손으로 가림 690~780) |
| 주행 시간 경고, 정지 | `settings.h` 타이머 값 | 8분, 10분 |
| 2단계 부품 | `HAS_FRONT_SONAR`, `HAS_WHEEL_SPEED` | `false`(1단계) |

## 2단계 값

동작은 [앞 장애물](../../docs/PROTOCOL-AND-FLOW.md#64-앞-장애물)의 도식에 있습니다. 실차에서 아직 맞추지 않은 값입니다.

| 값 | 위치 | 지금 |
| --- | --- | --- |
| 감속 시작, 출력 0 거리 | `FRONT_SLOW_CM`, `FRONT_STOP_CM` | 250cm, 100cm |
| 다가감으로 보는 차이 | `FRONT_CLOSING_CM` | 3cm(측정 한 번에, 약 50cm/s) |
| 긴급 제동 세기, 길이 | `FRONT_BRAKE_PCT`, `FRONT_BRAKE_MS` | 100%, 0.5초 |
| 바퀴 한 펄스의 거리(속도 표시) | `WHEEL_MM_PER_PULSE` | 220mm(70mm 바퀴에 표시 하나로 가정, 붙인 표시 수에 맞춰야 함) |
