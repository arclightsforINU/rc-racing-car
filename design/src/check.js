
// Stage 1 check section: the same three drawings, dimmed to one function's circuit.
const FT={'후진등':'rev','후방 초음파':'sonar','조향 서보':'steer','ESC':'esc','깜빡이':'turn','미등·브레이크':'tail','전조등':'head','와이퍼':'wiper','노트북 USB':'usb','로직 5V 줄':'v5 ~sonar ~lcd ~pot ~cds','GND ×3':'gnd ~head ~tail ~turn ~rev ~buzz ~esc ~steer ~wiper ~sonar ~pot ~cds ~lcd','가변저항':'pot','부저':'buzz','조도 센서':'cds','키트 LCD':'lcd'};
const tagged=side=>side.map(c=>({...c,f:FT[c.t]??''}));
wiring(document.getElementById('w1c'),{top:tagged(base.top),bot:tagged(base.bot)});
const DOT={sig:'var(--yl)',led:'var(--gn)',gnd:'#5b6472',v5:'var(--rd)',srv:'var(--or)',sen:'var(--bl)',pu:'var(--pu)'};
const N=(k,n)=>`<span class="wn" style="--c:${DOT[k]}">${n}</span>`;
const SW=(c,t)=>`<i class="sw" style="--c:${c}"></i>${t}`;
const BK=SW('#8a94a3','회색 선'), OR=SW(C.or,'주황 점퍼'), BL=SW(C.bl,'파랑 선'), GN=SW(C.gn,'초록 선');
const LED1=r=>`하나만 안 켜짐: 그 LED의 방향(긴 다리가 점퍼 쪽), 그 LED의 330Ω(${r}), 짧은 다리가 띠의 파란 − 줄에 꽂혔는지 봅니다.`;
const BK_EN=SW('#8a94a3','gray wire'), OR_EN=SW(C.or,'orange jumper'), BL_EN=SW(C.bl,'blue wire'), GN_EN=SW(C.gn,'green wire');
const LED1_EN=r=>`Only one LED is off: check that LED's direction (long leg toward the jumper), that LED's 330 ohm resistor (${r}), and that the short leg is in the blue (-) line of the strip.`;
const dbg=[
{id:'all',t:'전체',pin:'19가닥',c:'#5b6472',ph:'UNO 소켓에 꽂는 선 19가닥',ch:'먼저 확인',
 job:'1단계는 노트북 USB 선 하나로 조종 신호와 5V를 받아 조명 9개, 부저, ESC, 조향 서보, 와이퍼, 후방 초음파, 가변저항, 조도 센서, LCD를 움직입니다.',
 path:['디지털 10: D3 와이퍼 · D4 왼쪽 깜빡이 · D5 전조등 · D6 미등·브레이크 · D7 오른쪽 깜빡이 · D8 초음파 Trig · D9 ESC · D10 조향 서보 · D11 초음파 Echo · D13 후진등',
  '전원 4: 5V 1가닥(b10으로) · GND 3가닥(b14, 앞 레일 띠, 뒤 레일 띠로). GND 소켓 3개는 UNO 안에서 이어져 있어 어느 GND 소켓에 꽂아도 됩니다.',
  '아날로그 5: A0 가변저항 · A1 부저 · A2 조도 센서 · A4 LCD SDA · A5 LCD SCL'],
 chk:['비워 두는 소켓: D0, D1, D2, D12, A3, 3.3V, VIN. 여기에 꽂힌 선은 1단계 선이 아닙니다.',
  'UNO 소켓의 선이 19가닥보다 많거나 적으면 왼쪽 목록과 하나씩 맞춰 봅니다.',
  '선 색 규칙은 그림마다 다릅니다: 핀 배선도는 그 아래 설명, 미니 브레드보드와 쉴드 그림은 <a href="#stage1">1단계 배선</a>의 "이 그림의 색".',
  '켜고 끄는 순서는 <a href="#finish">다는 순서</a> 마지막 단계에 있습니다.'],
 en:{t:'All',pin:'19 wires',ph:'19 wires into the UNO sockets',ch:'Check first',
  job:'Stage 1 takes the control signal and the 5V from one laptop USB cable and runs 9 lights, the buzzer, the ESC, the steering servo, the wiper, the rear sonar, the potentiometer, the light sensor and the LCD.',
  path:['Digital, 10 wires: D3 wiper, D4 left turn signal, D5 headlights, D6 tail/brake lights, D7 right turn signal, D8 sonar Trig, D9 ESC, D10 steering servo, D11 sonar Echo, D13 reverse light',
   'Power, 4 wires: 5V 1 wire (to b10), GND 3 wires (to b14, the front rail strip and the rear rail strip). The 3 GND sockets are joined inside the UNO, so any GND socket will do.',
   'Analog, 5 wires: A0 potentiometer, A1 buzzer, A2 light sensor, A4 LCD SDA, A5 LCD SCL'],
  chk:['Sockets left empty: D0, D1, D2, D12, A3, 3.3V, VIN. A wire in any of these is not a stage 1 wire.',
   'If the UNO sockets hold more or fewer than 19 wires, compare them one by one with the list on the left.',
   'Wire color rules differ per drawing: the pin map explains them right below it; for the mini breadboard and shield drawings see "Colors in this drawing" in <a href="#stage1">Stage 1 wiring</a>.',
   'The power-on and power-off order is in the last step of <a href="#finish">Assembly order</a>.']}},
{id:'head',t:'전조등',pin:'D5',c:C.yl,
 job:'앞 흰 LED 2개. 버튼 3으로 끔 → 켬 → 자동(조도 센서가 어둡다고 하면 켬). 평소 밝기 40%, 방향패드 ↑를 누르는 동안 100%.',
 path:[`UNO D5 → ${N('sig',1)}노랑 선 → a1. 1줄 a~e 다섯 구멍은 브레드보드 안에서 이어져 있습니다.`,
  '1줄에서 330Ω 두 개가 가운데 홈을 건넙니다: e1 → f1, d1 → f2. LED마다 저항이 하나씩입니다.',
  `j1 → ${N('led',14)}초록 암 점퍼 → 전조등 왼쪽 LED 긴 다리(+). j2 → ${N('led',15)} → 오른쪽 LED 긴 다리(+).`,
  `LED 짧은 다리(−) → 앞 레일 띠의 파란 − 줄 → ${BK} 1가닥 → UNO GND.`],
 chk:[LED1('e1→f1 또는 d1→f2'),'둘 다 안 켜짐: 1번 선이 D5와 a1에 꽂혔는지, 앞 레일 띠의 GND 선이 UNO GND에 꽂혔는지 봅니다.',
  '앞 깜빡이까지 같이 안 켜지면 앞 띠 GND 선이나 띠의 − 줄 끊김입니다(GND 카드).','2줄 a~e는 비어 있는 것이 맞습니다.'],
 en:{t:'Headlights',
  job:'The 2 white LEDs at the front. Button 3 cycles off -> on -> auto (on when the light sensor says it is dark). Normal brightness 40%, 100% while D-pad up is held.',
  path:[`UNO D5 -> ${N('sig',1)}yellow wire -> a1. The five holes a-e of row 1 are connected inside the breadboard.`,
   'In row 1, two 330 ohm resistors bridge the center groove: e1 -> f1, d1 -> f2. Each LED has its own resistor.',
   `j1 -> ${N('led',14)}green female jumper -> long leg (+) of the left headlight LED. j2 -> ${N('led',15)} -> long leg (+) of the right LED.`,
   `LED short leg (-) -> blue (-) line of the front rail strip -> ${BK_EN} (1 wire) -> UNO GND.`],
  chk:[LED1_EN('e1->f1 or d1->f2'),'Both off: check that wire 1 is in D5 and a1, and that the front rail strip GND wire is in the UNO GND.',
   'If the front turn signals are also off, the front strip GND wire or the (-) line of the strip is broken (see the GND card).','Row 2 a-e is meant to be empty.']}},
{id:'tail',t:'미등·브레이크',pin:'D6',c:C.yl,
 job:'뒤 빨강 LED 2개. 시동 중 20%(미등), 브레이크를 밟으면 100%, 70% 넘게 세게 밟으면 4Hz로 깜빡입니다.',
 path:[`UNO D6 → ${N('sig',4)}노랑 선 → a7.`,'7줄에서 330Ω 두 개: e7 → f7, d7 → f8.',
  `j7 → ${N('led',20)} → 미등 왼쪽 LED +. j8 → ${N('led',21)} → 미등 오른쪽 LED +.`,`LED − → 뒤 레일 띠 − 줄 → ${BK} → UNO GND.`],
 chk:[LED1('e7→f7 또는 d7→f8'),'둘 다 안 켜짐: 4번 선(D6 → a7)과 뒤 레일 띠 GND 선.','뒤 조명, 부저, 초음파가 함께 안 되면 뒤 띠 GND 선부터 봅니다.','8줄 a~e는 비어 있는 것이 맞습니다.'],
 en:{t:'Tail/brake lights',
  job:'The 2 red LEDs at the back. 20% while the car is running (tail lights), 100% when the brake is pressed, and blinking at 4 Hz when pressed hard (over 70%).',
  path:[`UNO D6 -> ${N('sig',4)}yellow wire -> a7.`,'In row 7, two 330 ohm resistors: e7 -> f7, d7 -> f8.',
   `j7 -> ${N('led',20)} -> left tail LED +. j8 -> ${N('led',21)} -> right tail LED +.`,`LED - -> rear rail strip (-) line -> ${BK_EN} (1 wire) -> UNO GND.`],
  chk:[LED1_EN('e7->f7 or d7->f8'),'Both off: wire 4 (D6 -> a7) and the rear rail strip GND wire.','If the rear lights, the buzzer and the sonar all fail together, check the rear strip GND wire first.','Row 8 a-e is meant to be empty.']}},
{id:'turn',t:'깜빡이',pin:'D7 오른쪽 · D4 왼쪽',c:C.yl,
 job:'노랑 LED 4개(앞뒤 2개씩). 핸들을 30% 넘게 꺾으면 그쪽이 1.5Hz로 깜빡이고, 10% 안으로 돌아오면 꺼집니다. 방향패드 ←/→는 3번 깜빡임, 버튼 5 비상등은 양쪽 모두.',
 path:[`오른쪽: UNO D7 → ${N('sig',3)}노랑 선 → a4. 4줄에서 330Ω 두 개로 나뉩니다: e4 → f4(앞), d4 → f5(뒤).`,
  `j4 → ${N('led',17)} → 앞 오른쪽 LED +. j5 → ${N('led',18)} → 뒤 오른쪽 LED +.`,
  `왼쪽: UNO D4 → ${N('sig',2)}노랑 선 → a3. 3줄에서 330Ω e3 → f3, j3 → ${N('led',16)} → 앞 왼쪽 LED +.`,
  `뒤 왼쪽: 브레드보드 위 노랑 점퍼 b3 → a6이 신호를 6줄로 옮깁니다. 330Ω e6 → f6, j6 → ${N('led',19)} → 뒤 왼쪽 LED +.`,
  `앞 두 개의 − → 앞 레일 띠, 뒤 두 개의 − → 뒤 레일 띠. 띠마다 ${BK} → UNO GND.`],
 chk:['뒤 왼쪽만 안 켜짐: b3 → a6 점퍼.','오른쪽 앞뒤가 모두 안 켜지면 3번 선(D7 → a4), 왼쪽 앞뒤가 모두 안 켜지면 2번 선(D4 → a3).',
  '앞 두 개 또는 뒤 두 개만 같이 안 켜지면 그쪽 레일 띠 GND 선.','5줄 a~e는 비어 있는 것이 맞습니다(d4의 저항이 f5로 건너감).',
  '이전 판대로 D7 소켓에 가변저항 다리를 꽂았다면 뺍니다. 가변저항은 30~32번 점퍼로 a10·a12·a14에 이어집니다.'],
 en:{t:'Turn signals',pin:'D7 right / D4 left',
  job:'4 yellow LEDs (2 at the front, 2 at the back). Steering more than 30% makes that side blink at 1.5 Hz, and it stops when the wheel returns within 10%. D-pad left/right blinks 3 times; button 5 (hazard lights) blinks both sides.',
  path:[`Right: UNO D7 -> ${N('sig',3)}yellow wire -> a4. Row 4 splits into two 330 ohm resistors: e4 -> f4 (front), d4 -> f5 (rear).`,
   `j4 -> ${N('led',17)} -> front right LED +. j5 -> ${N('led',18)} -> rear right LED +.`,
   `Left: UNO D4 -> ${N('sig',2)}yellow wire -> a3. In row 3, 330 ohm e3 -> f3, j3 -> ${N('led',16)} -> front left LED +.`,
   `Rear left: the yellow jumper on the breadboard, b3 -> a6, moves the signal to row 6. 330 ohm e6 -> f6, j6 -> ${N('led',19)} -> rear left LED +.`,
   `The (-) of the two front LEDs -> front rail strip, the (-) of the two rear LEDs -> rear rail strip. Each strip: ${BK_EN} (1 wire) -> UNO GND.`],
  chk:['Only the rear left is off: the b3 -> a6 jumper.','If both right LEDs are off, wire 3 (D7 -> a4); if both left LEDs are off, wire 2 (D4 -> a3).',
   'If just the two front or just the two rear LEDs are off, check the GND wire of that rail strip.','Row 5 a-e is meant to be empty (the resistor at d4 jumps across to f5).',
   'If you plugged a potentiometer leg into the D7 socket as in the earlier version, pull it out. The potentiometer connects through jumpers 30-32 to a10, a12 and a14.']}},
{id:'rev',t:'후진등',pin:'D13',c:C.yl,
 job:'뒤 흰 LED 1개. R단에서 켜집니다.',
 path:[`UNO D13 → ${N('sig',5)}노랑 선 → a9.`,'9줄에서 330Ω e9 → f9.',`j9 → ${N('led',22)} → 후진등 LED +.`,`LED − → 암 점퍼 → 뒤 레일 띠 → ${BK} → UNO GND.`],
 chk:['전원을 넣거나, 프로그램을 올리거나, 노트북 프로그램을 연결할 때 후진등이 몇 번 깜빡이는 것은 정상입니다. UNO가 다시 켜질 때 D13을 깜빡입니다.',
  'D13은 UNO의 L 표시등과 같이 켜집니다. L은 켜지는데 후진등이 꺼져 있으면 5번 선, 330Ω, LED 방향, 뒤 띠를 봅니다.'],
 en:{t:'Reverse light',
  job:'1 white LED at the back. It lights in gear R.',
  path:[`UNO D13 -> ${N('sig',5)}yellow wire -> a9.`,'In row 9, 330 ohm e9 -> f9.',`j9 -> ${N('led',22)} -> reverse light LED +.`,`LED - -> female jumper -> rear rail strip -> ${BK_EN} (1 wire) -> UNO GND.`],
  chk:['It is normal for the reverse light to blink a few times when you power on, upload a program, or connect the laptop program. The UNO blinks D13 when it restarts.',
   'D13 lights together with the UNO "L" indicator. If L is on but the reverse light is off, check wire 5, the 330 ohm resistor, the LED direction and the rear strip.']}},
{id:'buzz',t:'부저',pin:'A1',c:C.yl,
 job:'차 위의 키트 부저. R단에서 1초마다 짧게 삑, 조종 신호가 끊기면 빠르게 삑삑. 거리에 따른 후방 경고음과 엔진음은 노트북이 냅니다.',
 path:[`UNO A1 → ${N('sig',13)}노랑 선 → b15.`,'15줄에서 220Ω e15 → f15.',`j15 → ${N('sig',29)}노랑 선 → 부저 +.`,`부저 − → 뒤 레일 띠 → ${BK} → UNO GND.`],
 chk:['부저의 + 표시(또는 긴 다리)가 29번 선 쪽인지 봅니다.','15줄 저항은 220Ω(빨강·빨강으로 시작)입니다. 330Ω(주황·주황으로 시작)과 바뀌지 않았는지 봅니다.','a15는 비어 있는 것이 맞습니다. 신호는 b15로 들어옵니다.'],
 en:{t:'Buzzer',
  job:'The kit buzzer on the car. In gear R it beeps briefly every second, and when the control signal is lost it beeps rapidly. The laptop makes the distance-based rear warning sounds and the engine sound.',
  path:[`UNO A1 -> ${N('sig',13)}yellow wire -> b15.`,'In row 15, 220 ohm e15 -> f15.',`j15 -> ${N('sig',29)}yellow wire -> buzzer +.`,`Buzzer - -> rear rail strip -> ${BK_EN} (1 wire) -> UNO GND.`],
  chk:['Check that the + mark (or long leg) of the buzzer is on the wire 29 side.','The row 15 resistor is 220 ohm (starts with red-red). Make sure it was not swapped with a 330 ohm (starts with orange-orange).','a15 is meant to be empty. The signal comes in at b15.']}},
{id:'esc',t:'ESC',pin:'D9',c:C.or,
 job:'모터의 속도와 방향. D9로 1000~2000µs 신호를 받습니다(1500 = 중립, 켤 때 3초 중립). ESC의 빨강 선은 5.6V를 내보내 조향 서보와 와이퍼의 전원이 됩니다.',
 path:[`신호: ESC 흰 선 → ${OR} → UNO D9. 브레드보드를 거치지 않습니다.`,`전원: ESC 빨강 → ${N('srv',23)} → f13. 13줄 f~j가 서보 + 줄(5.6V)이 됩니다.`,
  `GND: ESC 검정 → ${N('gnd',26)} → g14. 14줄 f~j(서보 GND 줄) → 브레드보드 위 검정 점퍼 f14 → e14 → 14줄 a~e → ${N('gnd',11)} b14 → UNO GND.`,
  '100µF가 j13(+)과 j14(−)에서 서보 전원의 흔들림을 받아 줍니다.'],
 chk:['서보 플러그는 가운데 자리가 +(빨강)입니다. 그림 색대로면 신호 점퍼와 + 점퍼가 둘 다 주황이므로, 흰 선 쪽 자리에서 나온 주황이 D9로 가야 합니다.',
  '신호를 안 받으면 GND 길(26번, f14 → e14 점퍼, 11번)부터 봅니다. GND가 UNO와 이어지지 않으면 ESC가 D9 신호를 읽지 못합니다.',
  '서보 + 줄(13줄 f~j, 5.6V)과 로직 5V 줄(10줄 a~e)은 절대 잇지 않습니다.','배터리를 꽂고 ESC 스위치를 켜야 서보 + 줄에 전기가 옵니다. 점검은 바퀴를 띄운 채로만 합니다.'],
 en:{t:'ESC',
  job:'Motor speed and direction. D9 receives a 1000-2000 us signal (1500 = neutral, 3 seconds of neutral at power-on). The red wire of the ESC outputs 5.6V, which powers the steering servo and the wiper.',
  path:[`Signal: ESC white wire -> ${OR_EN} -> UNO D9. It does not go through the breadboard.`,`Power: ESC red -> ${N('srv',23)} -> f13. Row 13 f-j becomes the servo + line (5.6V).`,
   `GND: ESC black -> ${N('gnd',26)} -> g14. Row 14 f-j (servo GND line) -> black jumper on the breadboard f14 -> e14 -> row 14 a-e -> ${N('gnd',11)} b14 -> UNO GND.`,
   'The 100 uF at j13 (+) and j14 (-) smooths out ripple on the servo power.'],
  chk:['In the servo plug the middle position is + (red). With the drawing colors the signal jumper and the + jumper are both orange, so the orange wire from the white-wire position must go to D9.',
   'If it gets no signal, check the GND path first (wire 26, the f14 -> e14 jumper, wire 11). If GND is not connected to the UNO, the ESC cannot read the D9 signal.',
   'Never connect the servo + line (row 13 f-j, 5.6V) to the logic 5V line (row 10 a-e).','The servo + line only gets power after you plug in the battery and switch the ESC on. Do the check only with the wheels off the ground.']}},
{id:'steer',t:'조향 서보',pin:'D10',c:C.or,
 job:'앞바퀴 방향. D10으로 1500 ± 750µs 신호를 받고, 가운데 2%는 직진으로 봅니다.',
 path:[`신호: 서보 흰 선 → ${OR} → UNO D10.`,`전원: 서보 빨강 → ${N('srv',24)} → g13. ESC가 f13으로 넣은 5.6V를 13줄에서 받습니다.`,
  `GND: 서보 검정 → ${N('gnd',27)} → h14 → 서보 GND 줄 → f14 → e14 점퍼 → ${N('gnd',11)} b14 → UNO GND.`],
 chk:['전혀 안 움직이면 ESC 스위치부터 봅니다. 이 서보의 전원은 ESC에서 옵니다.','플러그 가운데 자리가 +입니다. 흰 선 쪽 자리의 주황 점퍼가 D10으로 갑니다.','떨거나 제멋대로 움직이면 GND 길(27번, 점퍼, 11번)과 100µF 극성(긴 다리가 j13)을 봅니다.'],
 en:{t:'Steering servo',
  job:'Front wheel direction. D10 receives a 1500 +/- 750 us signal, and the middle 2% counts as straight ahead.',
  path:[`Signal: servo white wire -> ${OR_EN} -> UNO D10.`,`Power: servo red -> ${N('srv',24)} -> g13. Row 13 takes the 5.6V that the ESC feeds in at f13.`,
   `GND: servo black -> ${N('gnd',27)} -> h14 -> servo GND line -> f14 -> e14 jumper -> ${N('gnd',11)} b14 -> UNO GND.`],
  chk:['If it does not move at all, check the ESC switch first. This servo is powered from the ESC.','The middle position of the plug is +. The orange jumper at the white-wire position goes to D10.','If it jitters or moves on its own, check the GND path (wire 27, the jumper, wire 11) and the polarity of the 100 uF (long leg at j13).']}},
{id:'wiper',t:'와이퍼',pin:'D3',c:C.or,
 job:'SG90 와이퍼. 버튼 4로 끔 → 간헐(3초마다 1회) → 연속. 0~90° 한 번 왕복에 1.2초 이상.',
 path:[`신호: SG90 주황 선 → ${OR} → UNO D3.`,`전원: SG90 빨강 → ${N('srv',25)} → h13(서보 + 줄, ESC의 5.6V).`,`GND: SG90 갈색 → ${N('gnd',28)} → i14 → 서보 GND 줄 → 점퍼 → ${N('gnd',11)} → UNO GND.`],
 chk:['SG90은 선 색이 다릅니다: 주황 = 신호, 빨강 = +, 갈색 = GND.','안 움직이면 ESC 스위치(전원), 플러그 방향, GND 길 순서로 봅니다.'],
 en:{t:'Wiper',
  job:'SG90 wiper. Button 4 cycles off -> intermittent (once every 3 seconds) -> continuous. One 0-90 degree sweep there and back takes at least 1.2 seconds.',
  path:[`Signal: SG90 orange wire -> ${OR_EN} -> UNO D3.`,`Power: SG90 red -> ${N('srv',25)} -> h13 (servo + line, 5.6V from the ESC).`,`GND: SG90 brown -> ${N('gnd',28)} -> i14 -> servo GND line -> jumper -> ${N('gnd',11)} -> UNO GND.`],
  chk:['The SG90 wire colors are different: orange = signal, red = +, brown = GND.','If it does not move, check in this order: the ESC switch (power), the plug direction, the GND path.']}},
{id:'sonar',t:'후방 초음파',pin:'D8 Trig · D11 Echo',c:C.bl,
 job:'뒤 거리. R단에서 60ms마다 재서 노트북으로 보내고, 뒤 15cm 안이면 후진 출력을 0으로 막습니다.',
 path:[`VCC ← ${N('v5',7)}빨강 선 ← c10(10줄, 로직 5V 줄).`,`Trig ← ${BL} ← UNO D8. 브레드보드를 거치지 않습니다.`,`Echo → ${BL} → UNO D11. 브레드보드를 거치지 않습니다.`,`GND → 뒤 레일 띠 → ${BK} → UNO GND.`],
 chk:['Trig와 Echo가 바뀌면 거리가 안 나오고 R단에서 "센서 이상"이 뜹니다. D8 = Trig, D11 = Echo.','R단에서 계기판에 "센서 이상"이 뜨면 GND(뒤 띠)와 VCC(7번)부터 봅니다. 뒤에 손을 대도 뒤 거리가 "-"에서 바뀌지 않을 때도 같습니다.','센서 앞을 덮개나 선이 가리지 않는지 봅니다.'],
 en:{t:'Rear sonar',
  job:'Rear distance. In gear R it measures every 60 ms and sends the value to the laptop; if something is within 15 cm behind the car, the reverse output is forced to 0.',
  path:[`VCC <- ${N('v5',7)}red wire <- c10 (row 10, logic 5V line).`,`Trig <- ${BL_EN} <- UNO D8. It does not go through the breadboard.`,`Echo -> ${BL_EN} -> UNO D11. It does not go through the breadboard.`,`GND -> rear rail strip -> ${BK_EN} (1 wire) -> UNO GND.`],
  chk:['If Trig and Echo are swapped, no distance shows and gear R shows "sensor fault". D8 = Trig, D11 = Echo.','If the dashboard shows "sensor fault" in gear R, check GND (rear strip) and VCC (wire 7) first. The same applies when the rear distance stays at "-" even when you put a hand behind the car.','Check that no cover or wire blocks the front of the sensor.']}},
{id:'pot',t:'가변저항',pin:'A0',c:C.bl,
 job:'최대 출력 손잡이: 기어 상한을 20~100%로 줄입니다.',
 path:['가변저항은 판 위에 붙어 있고 브레드보드에 꽂지 않습니다. 암-암에 수-수를 꽂은 점퍼 3가닥의 암 끝이 핀에, 수 끝이 브레드보드에 꽂힙니다.',
  `핀 3(오른쪽) ← ${N('v5',30)}빨강 점퍼 ← a10(10줄 = 5V). 핀 1(왼쪽) → ${N('gnd',32)}검정 점퍼 → a14(14줄 = GND). 가운데 핀 2 → ${N('sen',31)}파랑 점퍼 → a12, 12줄 → ${N('sen',10)}파랑 선 → b12 → UNO A0.`,`10줄은 ${N('v5',6)}번 선(UNO 5V), 14줄은 ${N('gnd',11)}번 선(UNO GND)에서 받습니다.`],
 chk:['돌려도 출력 상한이 바뀌지 않으면(바퀴를 띄우고 1단에서 액셀을 끝까지 밟았을 때, 노트북 핸들 화면의 받은 값 "출력="이 끝까지 올리면 50, 끝까지 내리면 0이어야 함) 암 끝이 핀에 끝까지 들어갔는지(핀이 납작해 헐겁습니다), 수 끝이 a10·a12·a14에 들어갔는지 봅니다.','돌리는 방향이 반대로 느껴지면 핀 1번과 3번(a14와 a10의 점퍼)이 바뀐 것입니다. 동작은 같고 "끝까지 올림" 방향만 반대가 됩니다.'],
 en:{t:'Potentiometer',
  job:'The knob that lowers the upper limit of the maximum output (20-100% of the gear limit).',
  path:['The potentiometer is fixed on the board and is not plugged into the breadboard. It uses 3 jumpers, each a male-male jumper plugged into a female-female jumper: the female end goes on the pin, the male end into the breadboard.',
   `Pin 3 (right) <- ${N('v5',30)}red jumper <- a10 (row 10 = 5V). Pin 1 (left) -> ${N('gnd',32)}black jumper -> a14 (row 14 = GND). Middle pin 2 -> ${N('sen',31)}blue jumper -> a12, row 12 -> ${N('sen',10)}blue wire -> b12 -> UNO A0.`,`Row 10 is fed by wire ${N('v5',6)} (UNO 5V) and row 14 by wire ${N('gnd',11)} (UNO GND).`],
  chk:['If turning it does not change the output limit (with the wheels off the ground, full throttle in gear 1; the received value "output=" on the laptop steering screen should read 50 with the knob turned all the way up and 0 all the way down), check that the female ends are pushed all the way onto the pins (the pins are flat and loose) and that the male ends are in a10, a12 and a14.',
   'If the turning direction feels reversed, pins 1 and 3 (the jumpers at a14 and a10) are swapped. It works the same; only the "all the way up" direction is reversed.']}},
{id:'cds',t:'조도 센서',pin:'A2',c:C.bl,
 job:'주변 밝기. 전조등이 "자동"일 때 어두우면 전조등을 켭니다. 밝을수록 A2 값이 커집니다.',
 path:['조도 센서는 판 위 기둥 끝에 서서 덮개 지붕의 빛 구멍 바로 아래를 보고, 브레드보드에 꽂지 않습니다. 암 점퍼 끝 두 개가 센서 다리에 끼워지고, 수 끝이 브레드보드에 꽂힙니다. 점퍼는 기둥을 따라 올라갑니다.',`${N('v5',33)}빨강 점퍼 → e10(10줄 = 5V). ${N('sen',34)}파랑 점퍼 → e11(11줄).`,`11줄 → ${N('sen',9)}파랑 선 → b11 → UNO A2.`,
  '11줄 → 10kΩ c11 → c14(14줄 = GND), c칸을 따라 눕혀 꽂음. 순서로 보면 5V → 조도 센서 → A2 → 10kΩ → GND.'],
 chk:['10kΩ(갈색·검정으로 시작)는 c11과 c14에 꽂고, 가운데 홈을 건너지 않습니다.','전조등 자동(버튼 3 두 번)에서 센서를 손으로 가려도 전조등이 켜지지 않으면 10kΩ가 빠졌거나 c11·c14에 안 들어간 것입니다(늘 밝게 읽힘).','자동에서 밝은 곳에서도 전조등이 늘 켜져 있으면 33·34번 점퍼가 e10·e11이나 센서 다리에서 빠진 것이고, 덮개를 씌운 뒤에만 그러면 센서가 지붕 구멍 바로 아래에서 위를 보고 있지 않은 것입니다(늘 어둡게 읽힘): 기둥 높이나 자리를 맞춥니다. 6mm 구멍을 통해 보므로 덮개를 씌우면 덮개가 없을 때보다 빛을 덜 받습니다. 씌운 상태와 벗긴 상태에서 각각 한 번씩 점검합니다.','저절로 켜졌다 꺼졌다 하면 9번 선(b11 → A2)을 봅니다.'],
 en:{t:'Light sensor',
  job:'Ambient brightness. When the headlights are on "auto", they turn on when it is dark. The brighter it is, the larger the A2 value.',
  path:['The light sensor stands on a post on the board, looking at the spot right under the light hole in the cover roof, and is not plugged into the breadboard. Two female jumper ends go onto the sensor legs and the male ends go into the breadboard. The jumpers run up along the post.',
   `${N('v5',33)}red jumper -> e10 (row 10 = 5V). ${N('sen',34)}blue jumper -> e11 (row 11).`,`Row 11 -> ${N('sen',9)}blue wire -> b11 -> UNO A2.`,
   'Row 11 -> 10k ohm c11 -> c14 (row 14 = GND), laid flat along column c. In order: 5V -> light sensor -> A2 -> 10k ohm -> GND.'],
  chk:['The 10k ohm (starts with brown-black) goes in c11 and c14 and does not cross the center groove.',
   'With the headlights on auto (button 3 twice), if covering the sensor with your hand does not turn the headlights on, the 10k ohm is missing or not in c11 and c14 (it always reads bright).',
   'If in auto mode the headlights stay on even in a bright place, jumper 33 or 34 has come out of e10, e11 or the sensor legs; if this only happens after the cover is on, the sensor is not looking up from right under the roof hole (it always reads dark): adjust the post height or position. Because it looks through a 6 mm hole, the sensor gets less light with the cover on than without it. Check once with the cover on and once with it off.',
   'If it switches on and off by itself, check wire 9 (b11 -> A2).']}},
{id:'lcd',t:'LCD',pin:'A4 SDA · A5 SCL',c:C.gn,
 job:'운전자 얼굴. 1602 LCD(뒷면 I2C 어댑터)에 6단계 표정을 띄웁니다.',
 path:['LCD 뒷면 핀 4개(GND, VCC, SDA, SCL)에 암 점퍼를 꽂습니다.',`VCC ← ${N('v5',8)}빨강 ← d10(5V 줄). GND → ${N('gnd',12)}검정 → d14(GND 줄).`,
  `SDA ↔ ${GN} ↔ UNO A4. SCL ↔ ${GN} ↔ UNO A5. 둘 다 브레드보드를 거치지 않습니다.`],
 chk:['화면 불은 들어오는데 글자가 안 보이면 뒷면 파란 조정 나사를 돌립니다.','불도 안 들어오면 8번·12번 선. 글자가 안 나오면 SDA·SCL이 바뀌었는지 봅니다(A4 = SDA, A5 = SCL).',
  'LED + 점퍼도 초록입니다. LCD의 초록 2가닥은 UNO A4·A5로 바로 가고, LED의 초록 9가닥은 브레드보드 j1~j9에서 나갑니다.'],
 en:{t:'LCD',
  job:'The driver face. Shows a 6-level expression on the 1602 LCD (I2C adapter on the back).',
  path:['Plug female jumpers onto the 4 pins on the back of the LCD (GND, VCC, SDA, SCL).',`VCC <- ${N('v5',8)}red <- d10 (5V line). GND -> ${N('gnd',12)}black -> d14 (GND line).`,
   `SDA <-> ${GN_EN} <-> UNO A4. SCL <-> ${GN_EN} <-> UNO A5. Neither goes through the breadboard.`],
  chk:['If the backlight is on but no characters show, turn the blue adjustment screw on the back.','If the backlight is also off, check wires 8 and 12. If no characters appear, check whether SDA and SCL are swapped (A4 = SDA, A5 = SCL).',
   'The LED + jumpers are green too. The 2 green wires of the LCD go straight to UNO A4 and A5, while the 9 green wires of the LEDs leave from breadboard j1-j9.']}},
{id:'v5',t:'로직 5V 줄',pin:'5V',c:C.rd,
 job:'노트북 USB의 5V를 UNO가 받아 센서 쪽 부품에 나눠 줍니다.',
 path:[`UNO 5V → ${N('v5',6)}빨강 선 → b10. 10줄 a~e 다섯 구멍이 로직 5V 줄입니다.`,`10줄에 꽂힌 것: a10 → ${N('v5',30)} 가변저항 핀 3, c10 → ${N('v5',7)} 초음파 VCC, d10 → ${N('v5',8)} LCD VCC, e10 → ${N('v5',33)} 조도 센서.`,
  'LED와 부저는 각자 UNO 핀에서 전기를 받으므로 이 줄을 거치지 않습니다.'],
 chk:['5V 쪽 부품(초음파, LCD, 가변저항, 조도 센서)이 모두 안 되면 6번 선부터 봅니다.','10줄과 14줄(GND)을 바로 잇는 선이 있으면 합선입니다. UNO의 USB 보호 퓨즈가 끊겨 꺼지거나 노트북이 경고를 띄웁니다.',
  '10줄은 13줄 f~j(서보 + 줄, 5.6V)와 절대 잇지 않습니다.'],
 en:{t:'Logic 5V line',
  job:'The UNO takes the 5V from the laptop USB and passes it on to the sensor-side parts.',
  path:[`UNO 5V -> ${N('v5',6)}red wire -> b10. The five holes a-e of row 10 are the logic 5V line.`,`On row 10: a10 -> ${N('v5',30)} potentiometer pin 3, c10 -> ${N('v5',7)} sonar VCC, d10 -> ${N('v5',8)} LCD VCC, e10 -> ${N('v5',33)} light sensor.`,
   'The LEDs and the buzzer get their power from their own UNO pins, so they do not go through this line.'],
  chk:['If all the 5V parts (sonar, LCD, potentiometer, light sensor) fail, check wire 6 first.','A wire joining row 10 directly to row 14 (GND) is a short circuit. The UNO USB protection fuse trips and it shuts off, or the laptop shows a warning.',
   'Never connect row 10 to row 13 f-j (servo + line, 5.6V).']}},
{id:'gnd',t:'GND',pin:'GND ×3',c:C.gy,
 job:'모든 회로가 돌아오는 공통 길. UNO의 GND 소켓 3개는 안에서 이어져 있어 어느 소켓에 꽂아도 됩니다. ESC와 서보도 이 GND를 같이 써야 신호를 알아듣습니다.',
 path:[`UNO GND(첫 번째) → ${N('gnd',11)}검정 선 → b14. 14줄 a~e: a14 → ${N('gnd',32)} 가변저항 핀 1, c14 10kΩ, d14 → ${N('gnd',12)} LCD GND.`,
  `브레드보드 위 검정 점퍼 e14 → f14가 14줄 f~j(서보 GND 줄)와 잇습니다: g14 ${N('gnd',26)} ESC 검정, h14 ${N('gnd',27)} 조향 서보 검정, i14 ${N('gnd',28)} SG90 갈색, j14 100µF −.`,
  `UNO GND(두 번째) → ${BK} 1가닥 → 앞 레일 띠 − 줄: 앞 LED 4개의 −.`,`UNO GND(세 번째) → ${BK} 1가닥 → 뒤 레일 띠 − 줄: 뒤 LED 5개의 −, 초음파 GND, 부저 −.`],
 chk:['한 묶음이 같이 안 되면 그 묶음의 GND 선을 봅니다: 앞 조명 전부 → 앞 띠 선, 뒤 조명·부저·초음파 전부 → 뒤 띠 선, ESC·서보 전부 → e14 → f14 점퍼와 11번.',
  '레일 띠는 파란 − 줄만 씁니다. + 줄은 쓰지 않습니다.','− 줄이 가운데서 끊긴 띠(빨강·파랑 선이 가운데서 끊겨 있음)는 끊긴 양쪽의 − 줄을 짧은 수-수 점퍼로 이어야 합니다.'],
 en:{t:'GND',
  job:'The common return path of every circuit. The 3 GND sockets of the UNO are joined inside, so any socket will do. The ESC and the servos must share this GND too, or they cannot understand their signals.',
  path:[`UNO GND (first) -> ${N('gnd',11)}black wire -> b14. Row 14 a-e: a14 -> ${N('gnd',32)} potentiometer pin 1, c14 10k ohm, d14 -> ${N('gnd',12)} LCD GND.`,
   `The black jumper on the breadboard, e14 -> f14, joins row 14 f-j (servo GND line): g14 ${N('gnd',26)} ESC black, h14 ${N('gnd',27)} steering servo black, i14 ${N('gnd',28)} SG90 brown, j14 100 uF -.`,
   `UNO GND (second) -> ${BK_EN} (1 wire) -> front rail strip (-) line: the (-) of the 4 front LEDs.`,`UNO GND (third) -> ${BK_EN} (1 wire) -> rear rail strip (-) line: the (-) of the 5 rear LEDs, sonar GND, buzzer -.`],
  chk:['If one group fails together, check the GND wire of that group: all front lights -> front strip wire; all rear lights, buzzer and sonar -> rear strip wire; ESC and servos -> e14 -> f14 jumper and wire 11.',
   'The rail strips use only the blue (-) line. The + line is not used.','If the (-) line of a strip is split in the middle (the red and blue lines are broken in the middle), join the two (-) halves with a short male-male jumper.']}},
{id:'usb',t:'노트북 USB',pin:'D0 · D1 비움',c:C.pu,
 job:'노트북과 UNO 사이의 통신(조종 신호 받기, 상태 신호 보내기)과 UNO의 5V 전원. 둘 다 USB 케이블 하나가 맡습니다.',
 path:['USB 케이블만 꽂습니다. 핀 배선도의 보라 선 두 가닥은 케이블 안에서 D0·D1로 가는 통신을 그린 것입니다.','D0·D1 소켓에는 아무것도 꽂지 않습니다.'],
 chk:['D0·D1에 선이 꽂혀 있으면 프로그램 올리기와 통신이 실패할 수 있으니 뽑습니다.','2단계 블루투스(HC-06)가 이 두 핀을 쓰므로, 그때 꽂습니다.','통신이 0.3초 끊기면 차가 중립으로 서고, 비상등과 빠른 부저가 켜집니다.'],
 en:{t:'Laptop USB',pin:'D0 / D1 empty',
  job:'Communication between the laptop and the UNO (receiving control signals, sending status) and the 5V power for the UNO. One USB cable does both.',
  path:['Plug in only the USB cable. The two purple wires in the pin map show the communication to D0 and D1 inside the cable.','Nothing is plugged into the D0 and D1 sockets.'],
  chk:['A wire in D0 or D1 can make uploading and communication fail, so pull it out.','Stage 2 Bluetooth (HC-06) uses these two pins, so plug it in at that point.','If communication drops for 0.3 seconds, the car stops in neutral, and the hazard lights and the fast buzzer come on.']}}];
// One check view per stage: buttons, cards and the drawings in the section, dimmed to the chosen function.
const checkView=(sec,cards)=>{
 const fx=sec.querySelector('.fx'),dc=sec.querySelector('.dcards');
 fx.innerHTML=cards.map(d=>`<button type="button" data-id="${d.id}" style="--c:${d.c}">${d.t} <small>${d.pin}</small></button>`).join('');
 dc.innerHTML=cards.map(({id,t,pin,c,job,path,chk,ph='연결',ch='안 될 때 볼 곳'})=>`<article data-id="${id}" style="--c:${c}"><h3>${t} <span class="pl">${pin}</span></h3><p>${job}</p><div class="dgrid"><div><b>${ph}</b><ol>${path.map(x=>`<li>${x}</li>`).join('')}</ol></div><div><b>${ch}</b><ul>${chk.map(x=>`<li>${x}</li>`).join('')}</ul></div></div></article>`).join('');
 const pick=id=>{
  sec.dataset.sel=id;
  for(const e of sec.querySelectorAll('[data-f]')){const t=e.dataset.f.split(' ');e.classList.toggle('on',t.includes(id));e.classList.toggle('sh',t.includes('~'+id))}
  for(const b of fx.children)b.setAttribute('aria-pressed',b.dataset.id===id);
  for(const a of dc.children)a.classList.toggle('on',a.dataset.id===id);
 };
 fx.addEventListener('click',e=>{const b=e.target.closest('button');if(b)pick(b.dataset.id)});
 return pick;
};
const pick=checkView(document.getElementById('stage1-check'),dbg);
pick('all');
window.circuitCheck={dbg,pick}; // scripts/export_circuits.py reads these; the block scope hides the consts
// Stage 2 check section: the stage 2 pin map and shield view, dimmed to one part's circuit. Each card's job line is
// the part's working principle in a few sentences.
const FT2={'HC-06':'bt','초음파 앞·뒤':'sonar','바퀴 속도':'tcrt','로직 5V 줄':'aa ~bt ~sonar ~tcrt','GND ×3':'aa ~bt ~sonar ~tcrt','ESC':'~cap','조향 서보':'~cap','와이퍼':'~cap'};
const tagged2=side=>side.map(c=>({...c,f:FT2[c.t]??''}));
wiring(document.getElementById('w2c'),{top:tagged2(st2.top),bot:tagged2(st2.bot)});
const P=t=>`<b>원리:</b> ${t}`;
const dbg2=[
{id:'all',t:'전체',pin:'바뀌는 소켓 5',c:'#5b6472',ph:'2단계에 바뀌는 UNO 소켓',ch:'먼저 확인',
 job:'2단계는 USB 선 대신 블루투스(HC-06)로 조종 신호를 받고, AA 9V로 UNO를 켜고, 앞 초음파와 바퀴 속도 센서를 더합니다. 카메라와 배터리 경보기는 UNO와 선으로 잇지 않는 따로 된 장치입니다. 1단계 기능과 선은 그대로입니다.',
 path:[`새로 꽂음: D0 ← HC-06 TXD · D1 → ${N('pu',44)} → j17(HC-06 RXD 분압) · D2 ← TCRT5000 D0 · D12 ← 앞 초음파 Echo`,
  `D8: 뒤 초음파 Trig 선을 빼고 ${N('sen',35)}(D8 → a13)을 꽂습니다. 13줄 a~e에서 뒤 ${N('sen',36)}와 앞 ${N('sen',37)} Trig로 나뉩니다.`,
  'UNO 원형 전원 단자 ← AA 9V 플러그. 노트북 USB 선은 프로그램을 올릴 때만 꽂습니다.'],
 chk:['같은 줄 번호라도 왼쪽(a~e)과 오른쪽(f~j)은 다른 선입니다. 13줄 = D8 신호 / 서보 + 5.6V, 16줄 = 5V / GND, 17줄 = 분압 연결점 / D1. 반대쪽에 꽂으면 합선입니다.',
  'D0에 HC-06 TXD가 꽂힌 채로는 USB로 프로그램을 올릴 수 없습니다. 올릴 때만 그 선을 뺍니다.',
  '비우는 소켓: A3, 3.3V, VIN. 여기에 꽂힌 선은 2단계 선이 아닙니다.',
  '1단계 기능이 안 되면 <a href="#stage1-check">1단계 점검</a>을 봅니다.']},
{id:'bt',t:'블루투스 HC-06',pin:'D0 · D1',c:C.pu,
 job:P('UNO의 직렬 통신(115200bps)을 블루투스 전파로 바꿔 주는 "무선 선"입니다. 노트북은 HC-06을 직렬 포트로 보고, USB 선 때와 같은 조종 신호를 주고받습니다. 보내는 쪽(TX)은 받는 쪽(RX)에 엇갈려 잇습니다. HC-06 RXD는 3.3V용이라 UNO TX의 5V를 1kΩ·2kΩ로 나눠 5 × 2/3 = 3.3V로 낮춥니다.'),
 path:[`전원: d16 ${N('v5',39)} → HC-06 VCC, i16 ${N('gnd',42)} → HC-06 GND.`,
  `UNO → HC-06: D1 → ${N('pu',44)} → j17 → 1kΩ(f17 → e17) → 17줄 a~e → a17 ${N('pu',41)} → HC-06 RXD. 같은 줄의 2kΩ(d17 → f16)가 GND 둘째 줄로 갑니다.`,
  'HC-06 → UNO: HC-06 TXD → 수-암 점퍼 → UNO D0 소켓(브레드보드를 거치지 않음).'],
 chk:['HC-06 불: 빠르게 깜빡임 = 전원은 들어옴, 연결 안 됨. 계속 켜짐 = 노트북과 연결됨. 안 켜지면 39·42번 선.',
  '불은 계속 켜졌는데 차가 반응 없음: 속도가 공장값 9600 그대로이거나(AT+BAUD8로 115200), TXD·RXD 선이 바뀐 것.',
  '저항 색: 1kΩ = 갈색·검정·빨강, 2kΩ = 빨강·검정·빨강. 둘이 바뀌면 HC-06 RXD에 1.7V만 가서 노트북 → 차 신호가 안 갈 수 있습니다.',
  '노트북 포트: Mac은 /dev/cu.HC-06, Windows는 블루투스 COM 포트 중 "발신". 페어링 PIN 1234.']},
{id:'cam',t:'카메라 ESP32-CAM',pin:'UNO와 연결 없음',c:C.gn,
 job:P('카메라가 찍은 영상을 보드 안의 ESP32 칩이 JPEG로 압축해 자체 Wi-Fi(RC-CAM)로 보냅니다. 노트북이 이 Wi-Fi에 접속해 영상을 받습니다. 차의 조종(블루투스)과는 따로 된 전파라 카메라가 끊겨도 운전에는 영향이 없습니다. 전원은 보조배터리 5V입니다.'),
 path:['주행: 보조배터리 → USB-TTL 케이블 빨강 → ESP32-CAM 5V, 검정 → GND. 초록·흰 선은 비웁니다.',
  '프로그램을 올릴 때: 케이블을 노트북에 꽂고 초록(TXD) → U0R, 흰(RXD) → U0T, IO0 → GND 점퍼. RST를 누르고 올린 뒤 IO0 점퍼를 빼고 RST를 다시 누릅니다.'],
 chk:['프로그램이 안 올라가고 "Failed to connect to ESP32: Wrong boot mode detected"가 나오면: IO0이 GND에 점퍼로 이어져 있는지, 점퍼를 꽂은 뒤 RST를 눌렀는지 봅니다.',
  '"Timed out waiting for packet header"가 나오면: 초록(TXD)이 U0R, 흰(RXD)이 U0T에 꽂혔는지 봅니다(서로 바뀌면 안 됩니다). 점퍼와 RST도 다시 봅니다.',
  '"Brownout detector was triggered"가 나오거나 혼자 자꾸 다시 켜지면: 케이블이나 보조배터리가 약한 것입니다(전파를 쏠 때 전류가 큼). 케이블부터 바꾸고, 전원이 5V 핀에 꽂혔는지(3V3 핀이 아님) 봅니다.',
  '시리얼 모니터에 "camera init error"가 나오면: 카메라 리본 케이블입니다. 걸쇠를 올리고 끝까지 넣은 뒤 걸쇠를 내립니다. "PSRAM not found"면 보드를 AI Thinker ESP32-CAM으로 고르고 다시 올립니다. 이때도 RC-CAM Wi-Fi는 뜹니다.',
  'Wi-Fi 목록에 RC-CAM이 없으면: IO0 점퍼가 아직 꽂혀 있는지(꽂혀 있으면 프로그램이 안 돎) 봅니다. 점퍼를 빼고 RST를 누르고, 그래도 없으면 프로그램을 올렸는지 봅니다.',
  '영상이 한 곳에서만 나오면: 영상은 한 번에 한 화면에서만 나옵니다. 휴대폰과 RC Cockpit이 함께 볼 수 없습니다.',
  '업로드에서 "No serial data received"가 나오고 다른 것은 다 맞으면: 검정 선이나 IO0 점퍼가 U0T 옆 모서리 "GND"에 꽂혔는지 봅니다. 일부 보드에서 그 핀은 GND가 아니라 GND/R(리셋 선)입니다. 검정 선은 5V 옆 GND, IO0 점퍼는 IO0 옆 GND에 꽂습니다.',
  'VCC 핀은 전원 입력이 아니라 출력입니다. 5V를 VCC에 꽂으면 보드가 망가질 수 있습니다. 전원은 5V 핀에만 꽂습니다.',
  '접속 비밀번호 rccar1234, 브라우저 주소 http://192.168.4.1']},
{id:'aa',t:'전원 AA 9V',pin:'원형 단자 · 5V·GND 둘째 줄',c:C.rd,
 job:P('AA 6개(9V)가 UNO 원형 단자로 들어가면 UNO 안의 정전압 칩이 5V로 낮춥니다. 남는 4V는 열이 됩니다(0.25A에서 약 1.2W). 이 5V가 5V 소켓 → 6번 선 → 10줄로 나와 로직 부품 전부를 켭니다. USB가 같이 꽂혀도 UNO가 9V 쪽을 골라 노트북으로 전기가 거꾸로 가지 않습니다. 1단계에서 꽉 찬 10줄(5V)과 14줄(GND)은 점퍼로 16줄에 둘째 줄을 만듭니다.'),
 path:['AA 홀더 DC 플러그 → UNO 원형 전원 단자(플러그 가운데가 +).',
  `UNO 5V → ${N('v5',6)} → b10. 점퍼 c10 → a16 = 5V 둘째 줄(16줄 a~e): 뒤 초음파 ${N('v5',7)}, 앞 초음파 ${N('v5',38)}, HC-06 ${N('v5',39)}, TCRT ${N('v5',40)}.`,
  `UNO GND → ${N('gnd',11)} → b14. 점퍼 d14 → g16 = GND 둘째 줄(16줄 f~j): 2kΩ, LCD ${N('gnd',12)}, HC-06 ${N('gnd',42)}, TCRT ${N('gnd',43)}.`],
 chk:['플러그를 꽂아도 UNO의 초록 ON 불이 안 켜지면 건전지 방향과 플러그가 끝까지 들어갔는지 봅니다. 플러그 극성이 반대면 켜지지 않을 뿐 고장 나지는 않습니다.',
  'UNO가 저절로 다시 켜지거나 LCD가 흐려지면 건전지가 약한 것입니다. 새 6개로 바꿉니다.',
  '16줄 a~e와 f~j를 바로 잇는 선이 있으면 5V와 GND의 합선입니다.',
  '플러그 선이 UNO까지 안 닿으면 5.5 × 2.1mm DC 연장선을 씁니다.']},
{id:'sonar',t:'초음파 앞·뒤',pin:'Trig D8 · Echo D12/D11',c:C.bl,
 job:P('Trig에 짧은 신호(10µs)를 주면 센서가 초음파를 쏘고, 소리가 물체에 맞고 돌아올 때까지 Echo를 HIGH로 둡니다. UNO가 그 시간을 재서 거리로 바꿉니다(약 58µs = 1cm). 두 센서가 Trig(D8)를 같이 써서 함께 쏘지만 서로 반대쪽을 보므로 섞이지 않고, UNO는 번갈아 한쪽 Echo만 읽습니다.'),
 path:[`Trig: UNO D8 → ${N('sen',35)} → a13. 13줄 a~e에서 b13 ${N('sen',36)} → 뒤 Trig, c13 ${N('sen',37)} → 앞 Trig.`,
  'Echo: 뒤 → UNO D11, 앞 → UNO D12(둘 다 소켓에 바로).',
  `VCC: b16 ${N('v5',7)} → 뒤, c16 ${N('v5',38)} → 앞(5V 둘째 줄).`,
  'GND: 뒤 → 뒤 레일 띠, 앞 → 앞 레일 띠의 − 줄.'],
 chk:['30cm 앞에 손을 대도 거리가 "-"(반사 없음)이면 그 센서의 Echo 선(D11/D12)과 VCC·GND.',
  '앞뒤가 둘 다 안 되면 35번(D8 → a13)과 13줄 a~e. 13줄 f~j(서보 + 줄)에 꽂으면 안 됩니다.',
  '계기판에 "센서 이상"이 뜨면 Trig와 Echo가 바뀐 것. 앞으로 가는 선은 수-암 2개를 이은 것이라 이음새가 빠지기 쉽습니다.']},
{id:'tcrt',t:'바퀴 속도 TCRT5000',pin:'D2',c:C.bl,
 job:P('적외선 LED를 쏘고 반사된 빛을 받는 센서입니다. 바퀴 안쪽의 흰 테이프처럼 반사가 강한 곳이 지나가면 모듈의 D0(OUT) 신호가 바뀌고 작은 불이 켜집니다. UNO는 D2(바뀌는 순간을 바로 잡는 인터럽트 핀)로 이를 한 바퀴에 한 번 세고, 바퀴 둘레 220mm × 바퀴 수 ÷ 시간으로 속도를 냅니다. 흰색과 검은색을 가르는 기준은 파란 감도 조절기로 맞춥니다.'),
 path:[`VCC e16 ${N('v5',40)} · GND j16 ${N('gnd',43)}.`,'D0(또는 OUT) → 수-암 점퍼 → UNO D2 소켓. A0 핀이 있으면 비웁니다.'],
 chk:['바퀴를 손으로 천천히 돌릴 때 흰 표시가 지나면 모듈의 신호 불이 켜졌다 꺼져야 합니다. 늘 켜짐이나 늘 꺼짐이면 감도 조절기를 돌립니다.',
  '불은 깜빡이는데 속도가 0이면 D2 선. 주문한 모듈(SZH-CH027)은 핀이 3개(VCC, GND, D0)일 수 있으니 출력 핀 이름을 보고 D2에 꽂습니다.',
  '전원 불도 안 켜지면 40·43번 선. 센서와 바퀴 사이는 2~10mm.']},
{id:'bx100',t:'리포 경보기 BX100',pin:'밸런스 플러그',c:C.or,
 job:P('리포의 흰 밸런스 플러그(가는 선 3가닥)로 셀 2개의 전압을 하나씩 재서 숫자로 보여 주고, 셀 하나라도 3.5V 아래로 내려가면 큰 소리를 냅니다. 차 회로와는 연결되지 않습니다. 1단계 코드는 배터리를 재지 않으므로 이것이 배터리 잔량을 보는 유일한 방법입니다.'),
 path:['리포 밸런스 플러그(2S: 선 3가닥) → BX100 핀 줄의 −, 1, 2. 검정 선이 − 핀, 가운데 선이 1, 빨강이 2입니다.',
  '꽂으면 확인음과 함께 셀 전압이 차례로 나옵니다. 리포 주 전원선은 건드리지 않습니다.'],
 chk:['셀당 4.2V = 완충, 약 3.8V = 절반쯤, 3.5V = 경보. 3.0V 아래로 내려간 배터리는 충전하지 않습니다.',
  '숫자가 안 나오면: 플러그 방향(검정이 −)과 꽂힌 깊이를 봅니다.',
  '꽂자마자 큰 소리가 나면: 셀 하나가 경보 전압 아래입니다. 충전하고 숫자를 다시 봅니다(경보 전압은 제품에서 2.7~3.8V로 바꿀 수 있습니다).',
  '다 쓰면 뽑습니다. 꽂혀 있으면 배터리를 계속 씁니다.']},
{id:'cap',t:'서보 전원 470µF',pin:'j13 · j14',c:C.or,
 job:P('서보가 움직이기 시작하는 순간 전류가 크게 늘면 ESC의 5.6V가 잠깐 내려갑니다. 콘덴서가 저장해 둔 전기를 그 순간 대신 내서 전압이 덜 내려가게 합니다. 계산상 최악일 때 100µF는 약 4.3V, 470µF는 약 5.3V까지 수십 µs 동안 내려가고, 서보는 둘 다 정상 동작합니다. 470µF가 오기 전에는 100µF를 그대로 둡니다.'),
 path:[`+ 긴 다리 → j13(서보 + 줄, ESC 빨강 ${N('srv',23)}과 같은 줄).`,'− 짧은 다리(띠 쪽) → j14(서보 GND 줄).'],
 chk:['방향이 바뀌면 콘덴서가 터질 수 있습니다. 띠가 있는 다리가 j14입니다.',
  '조향을 빠르게 꺾을 때 모터가 순간 멈추거나 서보가 떨리면 470µF로 바꿉니다.']}];
const check2=document.getElementById('stage2-check');
const pick2=checkView(check2,dbg2);
pick2('all');
// A part card's link in the stage 2 section selects its card here; the link's href scrolls here.
document.getElementById('stage2').addEventListener('click',e=>{const a=e.target.closest('a[data-pick]');if(a)pick2(a.dataset.pick)});
// Each card gathers what the stage 2 section says about its parts, copied from there so the two cannot differ: the
// part cards' drawing and photos (scripts/parts2.py CARDS), the order steps and "1단계에서 바뀌는 것" items tagged
// with the card (data-mod), the rows of the places table, and the part cards' 차에서 자리 and 확인.
// wires: the order's wiring step is the card's own 연결 list; proc: a longer procedure (scripts/parts2_wiring.py).
const MOD={bt:{parts:['hc06'],places:['HC-06'],wires:true},cam:{parts:['cam','bank'],places:['ESP32-CAM','보조배터리'],proc:'cam-upload'},
 aa:{parts:['aa'],places:['AA 홀더'],wires:true},sonar:{parts:['sonar'],places:['앞 초음파','앞 GND 레일 띠'],wires:true},
 tcrt:{parts:['tcrt'],places:['TCRT5000'],wires:true},bx100:{parts:['bx100'],places:['BX100']},cap:{parts:['cap'],places:[]}};
// The drawings of the parts that have no UNO wiring are templates in the stage 2 section (scripts/parts2_wiring.py).
const WIRING_TEMPLATE={cam:'cam-wiring',bx100:'bx100-wiring'};
const term=(card,name)=>[...card.querySelectorAll('dt')].find(dt=>dt.textContent===name).nextElementSibling.innerHTML;
const more=(title,html)=>`<details class="more"><summary>${title}</summary>${html}</details>`;
const steps=(id,m)=>{
 const own=e=>e.dataset.mod.split(' ').includes(id),items=[];
 for(const li of document.querySelectorAll('#stage2-steps>li')){
  if(li.dataset.slot==='moves'){
   const mv=[...document.querySelectorAll('#stage2-moves li')].filter(own);
   if(mv.length)items.push('1단계에서 바꿉니다(나머지 1단계 선은 그대로):<ol>'+mv.map(x=>`<li>${x.innerHTML}</li>`).join('')+'</ol>');
  }else if(li.dataset.slot==='wires'){if(m.wires)items.push('선을 꽂습니다: 위 "연결"과 같습니다.')}
  else if(own(li))items.push(li.innerHTML);
 }
 return `<ol>${items.map(x=>`<li>${x}</li>`).join('')}</ol>`
  +(m.proc?'<p><b>프로그램 올리는 순서와 화면에 보이는 것</b></p>'+document.getElementById(m.proc).innerHTML:'');
};
const placeRows=[...document.querySelectorAll('#stage2-places ~ table tbody tr')];
const place=m=>{
 const cards=m.parts.map(p=>document.getElementById('pt2-'+p));
 const rows=m.places.map(n=>placeRows.find(tr=>tr.cells[0].textContent===n).outerHTML).join('');
 return cards.map(c=>`<p>${term(c,'차에서 자리')}</p>`).join('')
  +(rows?`<table><thead><tr><th>부품</th><th>자리</th><th>방향·고정</th></tr></thead><tbody>${rows}</tbody></table>`:'')
  +cards.map(c=>`<p><b>확인:</b> ${term(c,'확인')}</p>`).join('');
};
for(const a of check2.querySelectorAll('.dcards>article')){
 const id=a.dataset.id,m=MOD[id];
 if(!m)continue;
 a.querySelector('p').after(...m.parts.map(p=>document.querySelector(`#pt2-${p} .figs`).cloneNode(true)));
 const tpl=document.getElementById(WIRING_TEMPLATE[id]);
 if(tpl)a.querySelector('.dgrid').before(tpl.content.cloneNode(true));
 a.insertAdjacentHTML('beforeend',more('꽂는 순서',steps(id,m))+more('차에서 자리와 확인',place(m)));
}
const nav=document.querySelector('nav'),navRO=new ResizeObserver(()=>document.documentElement.style.setProperty('--navh',nav.offsetHeight+'px'));
navRO.observe(nav);
