# Stage 2 parts section: for each part ordered for stage 2 its look, pins and where each pin goes (the plan in
# bb2.py), its place in the car, and what to check; then the table of places and the order of work. Same card
# layout as the stage 1 parts (parts.py); the drawings are common shapes, not the exact product.
import json
import sys
from pathlib import Path

from bb import BADGE
from bb2 import H, WIRES
from parts import CSS, PROP, lead, svg, t
from parts2_wiring import bx100_template, cam_template, cam_upload_template

INK2 = '#151a22'


def wire(hole):
    """Numbered badge plus hole name, as in the list of stage 2 wires."""
    return f'<span class="wn" style="--c:{BADGE[H[hole][0]]}">{WIRES[hole]}</span><b>{hole}</b>'


def module(w, h, fill, title, pins, extra='', pin_y=None, step=86, ink='#ffffff'):
    """A part seen from above: its board, a title on it, and its pins along the bottom edge, each with a lead down to
    its name and where it goes. pins: (name, destination) left to right."""
    pin_y = h if pin_y is None else pin_y
    o = f'<rect x="10" y="10" width="{w}" height="{h - 10}" rx="6" fill="{fill}"/>' + extra
    o += t(10 + w / 2, 34, title, 14, 'middle', 700, ink)
    x0 = 10 + w / 2 - step * (len(pins) - 1) / 2
    for i, (name, dest) in enumerate(pins):
        px = 10 + w / 2 - 9 * (len(pins) - 1) + 18 * i
        lx = x0 + i * step
        o += f'<rect x="{px - 3}" y="{pin_y}" width="6" height="22" fill="#c9a24a"/>' + lead(px, pin_y + 24, lx, pin_y + 48)
        o += t(lx, pin_y + 66, name, 14, 'middle', 700) + t(lx, pin_y + 85, dest, 13, 'middle')
    width = max(w + 20, step * len(pins) + 10)
    return o, width, pin_y + 92


def drawing(label, w, h, fill, title, pins, extra='', pin_y=None, step=86, ink='#ffffff'):
    body, width, height = module(w, h, fill, title, pins, extra, pin_y, step, ink)
    shift = (width - w - 20) / 2
    return svg(width, height, label, f'<g transform="translate({shift:g} 0)">{body}</g>')


HC06 = drawing('HC-06 블루투스 모듈: 핀 VCC, GND, TXD, RXD', 300, 120, '#2c6fb5', 'HC-06 (받침보드 위)',
               [('VCC', '39번 d16'), ('GND', '42번 i16'), ('TXD', 'UNO D0'), ('RXD', '41번 a17')],
               '<path d="M34 54 h20 v14 h14 v-14 h14 v14 h14 v-14 h14" fill="none" stroke="#e8c770" stroke-width="3"/>'
               + t(160, 70, '안테나 쪽', 12, 'start', 400, '#dbe8f7'))
TCRT = drawing('TCRT5000 모듈: 센서 머리, 감도 조절기, 핀 VCC, GND, D0, A0', 300, 120, '#1f5f8a', 'TCRT5000 (바퀴 속도)',
               [('VCC', '40번 e16'), ('GND', '43번 j16'), ('D0', 'UNO D2'), ('A0', '비움')],
               '<rect x="20" y="48" width="46" height="34" rx="3" fill="#1b1b1b"/>'
               '<circle cx="33" cy="65" r="7" fill="#3a6fd8"/><circle cx="53" cy="65" r="7" fill="#111"/>'
               '<circle cx="120" cy="66" r="12" fill="#2f6fd6" stroke="#e8e8e8" stroke-width="2"/>'
               + t(22, 100, '센서 머리 (바퀴를 봄)', 12, 'start', 400, '#dbe8f7') + t(140, 71, '감도 조절', 12, 'start', 400, '#dbe8f7'))
SONAR = drawing('앞 HC-SR04 초음파 센서: 핀 VCC, Trig, Echo, Gnd', 300, 120, '#2c6fb5', 'HC-SR04 (앞)',
                [('VCC', '38번 c16'), ('Trig', '37번 c13'), ('Echo', 'UNO D12'), ('Gnd', '앞 띠 − 줄')],
                ''.join(f'<circle cx="{cx}" cy="72" r="28" fill="#c9ccd1" stroke="#8a8f96" stroke-width="2"/>'
                        f'<circle cx="{cx}" cy="72" r="19" fill="#8f949b"/>' for cx in (80, 240)))
CAM = drawing('ESP32-CAM: 카메라 렌즈, 안테나, 아래 핀 5V, GND, U0R, U0T, IO0', 330, 150, '#2b2b2b', 'ESP32-CAM (뒷면 핀 중 쓰는 것)',
              [('5V', '빨강'), ('GND', '검정'), ('U0R', '올릴 때 초록'), ('U0T', '올릴 때 흰'), ('IO0', '올릴 때 GND')],
              '<rect x="120" y="46" width="70" height="62" rx="4" fill="#3a3a3a"/><circle cx="155" cy="77" r="22" fill="#111" stroke="#777" stroke-width="3"/>'
              '<circle cx="155" cy="77" r="9" fill="#2a3a6a"/>' + t(200, 82, '렌즈 (앞면 구멍)', 12, 'start', 400, '#e0e0e0'), step=96)
AA = drawing('AA 건전지 6개 홀더와 DC 플러그', 300, 110, '#262626', 'AA × 6 홀더 (9V)',
             [('DC 플러그', 'UNO 원형 전원 단자')],
             ''.join(f'<rect x="{22 + i * 46}" y="46" width="40" height="26" rx="10" fill="#7a7f87"/>' for i in range(6))
             + t(160, 96, '58 × 93 × 16mm, 건전지 넣으면 약 160g', 12, 'middle', 400, '#cfd3d8'))
BANK = drawing('보조배터리와 USB-TTL 케이블', 300, 110, '#d8dbe0', '보조배터리 5000mAh',
               [('빨강', 'CAM 5V'), ('검정', 'CAM GND'), ('초록·흰', '주행 때 비움')],
               '<rect x="250" y="44" width="40" height="20" rx="3" fill="#555"/>' + t(270, 80, 'USB-A', 12, 'middle', 700, '#444')
               + t(30, 70, '138 × 68 × 10mm', 12, 'start', 400, '#444'), ink=INK2)
BX100 = drawing('BX100 리포 경보기: 표시창, 밸런스 플러그 핀', 260, 120, '#1b1b1b', 'BX100 경보기',
                [('−', '밸런스 검정'), ('1', '밸런스 가운데'), ('2', '밸런스 빨강')],
                '<rect x="70" y="46" width="120" height="40" rx="3" fill="#2a1414"/>' + t(130, 75, '7.8', 24, 'middle', 700, '#ff4d4d'))
CAP = drawing('470µF 콘덴서: 긴 다리 +, 띠 쪽 짧은 다리 −', 220, 120, 'none', '',
              [('+ 긴 다리', 'j13'), ('− 띠 쪽', 'j14')],
              '<rect x="85" y="10" width="70" height="110" rx="8" fill="#1b1b1b"/><rect x="137" y="10" width="14" height="110" fill="#9aa3ad"/>'
              + t(110, 70, '470µF', 13, 'middle', 700, '#ffffff') + t(144, 70, '−', 16, 'middle', 700, '#1b1b1b'))

C = {'hc06': 'var(--pu)', 'tcrt': 'var(--bl)', 'sonar': 'var(--bl)', 'cam': 'var(--gn)', 'aa': 'var(--rd)', 'bank': 'var(--rd)',
     'bx100': 'var(--or)', 'cap': 'var(--or)'}


# Real photos of each part, side by side with the drawing in its card; the 2단계 점검 cards copy the same figures
# (design/src/check.js). Files are DeviceMart product photos: photos/order-NN.jpg is the order's main photo,
# photos/part2-*.jpg are detail photos from the product page.
PHOTOS = {
    'hc06': [('order-04', 'HC-06 모듈'), ('part2-hc06-1', '앞면, 핀 4개')],
    'cam': [('order-10', 'ESP32-CAM과 카메라'), ('part2-cam-1', '앞면, 핀 이름이 인쇄됨'), ('part2-cam-2', '핀 배치도')],
    'bank': [('order-12', '보조배터리'), ('order-11', 'USB-TTL 케이블')],
    'aa': [('order-09', 'AA 6개 홀더'), ('part2-aa-1', '뒷면과 DC 플러그')],
    'sonar': [('order-02', '초음파 센서 HC-SR04'), ('part2-sonar-1', '앞면, 핀 이름이 인쇄됨'), ('part2-sonar-2', '뒷면, 핀 이름이 인쇄됨')],
    'tcrt': [('order-03', 'TCRT5000 센서'), ('part2-tcrt-1', '핀 이름이 인쇄된 면 (OUT, VCC, GND)'), ('part2-tcrt-2', '센서 머리가 있는 면')],
    'bx100': [('order-08', 'BX100 경보기')],
    'cap': [('order-07', '470µF 콘덴서')],
}


def photos(cid, alt):
    figs = ''.join(f'<figure><img src="photos/{f}.jpg" alt="{alt} {c}" loading="lazy"><figcaption>{c} (판매처 상품 사진)</figcaption></figure>'
                   for f, c in PHOTOS[cid])
    return f'<div class="phs">{figs}</div>'


def card(cid, title, fig, items):
    dl = '<dl>' + ''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in items) + '</dl>'
    return (f'<article class="pt" id="pt2-{cid}" style="--c:{C[cid]}"><h3>{title} <span class="tag" style="--c:var(--or)">2단계</span></h3>'
            f'<div class="figs"><div class="board real"><figure>{fig}</figure></div>{photos(cid, title)}</div>{dl}</article>')


CARDS = [
    card('hc06', 'HC-06 블루투스', HC06, [
        ('생김새', '파란 받침보드 위 작은 무선 보드, 핀 4개(VCC, GND, TXD, RXD). 핀 순서는 제품마다 다르므로 보드에 인쇄된 이름을 따릅니다.'),
        ('꽂는 곳', f'VCC {wire("d16")} · GND {wire("i16")} · RXD {wire("a17")}(UNO D1 → 1kΩ → 2kΩ로 낮춘 3.3V) · TXD → UNO D0 소켓에 바로. 암 끝을 HC-06 핀에, 수 끝을 구멍이나 소켓에 꽂습니다.'),
        ('차에서 자리', PROP + '판 위, LCD 받침과 UNO 사이(차 앞 끝에서 180~217mm), 가운데에서 오른쪽 6mm ~ 왼쪽 10mm. 핀이 UNO 쪽을 봅니다. 왼쪽의 가변저항, 오른쪽의 서보 플러그와 닿지 않는 자리입니다. 금속에 감싸지 않습니다.'),
        ('확인', '차에 달기 전에 AT 명령으로 115200bps로 바꿉니다. 켜면 빨간 불이 빠르게 깜빡이고, 노트북과 연결되면 계속 켜집니다. 스케치를 올릴 때는 D0 소켓의 TXD 선을 뽑고, 다 올린 뒤 다시 꽂습니다. TXD가 D0에 꽂혀 있는 동안은 노트북 → 차 조종이 USB로 닿지 않고 블루투스로만 됩니다(차 → 노트북 데이터는 USB로도 보입니다).')]),
    card('cam', 'ESP32-CAM', CAM, [
        ('생김새', '27 × 40.5mm 검은 보드, 렌즈가 달린 카메라, 뒷면에 핀 8개씩 두 줄. 핀 이름은 보드 인쇄를 따릅니다. microSD 카드 슬롯이 있지만 카드는 필요 없습니다(rc_cam은 Wi-Fi로 영상을 보내고 SD를 쓰지 않습니다).'),
        ('꽂는 곳', 'UNO와 잇지 않습니다. 주행 때는 USB-TTL 케이블의 빨강을 5V, 검정을 GND에만 꽂고 케이블 USB 끝을 보조배터리에 꽂습니다. 프로그램을 올릴 때는 케이블을 노트북에 꽂고 초록(TXD)을 U0R, 흰(RXD)을 U0T에 더 꽂고, IO0을 GND에 이은 채 리셋합니다. 케이블 색은 흔한 색이므로 케이블에 적힌 이름을 따릅니다.'),
        ('차에서 자리', '렌즈를 덮개 앞면의 10mm 구멍(가운데, 높이 85mm)에 맞춥니다. ' + PROP + '보드를 가로로 눕혀(긴 쪽이 좌우) 앞 초음파보다 안쪽(앞면에서 약 16mm)에 세웁니다.'),
        ('확인', '켜면 Wi-Fi RC-CAM이 보이고, 프로그램의 카메라 화면에 영상이 나와야 합니다. 노트북 하나로 블루투스와 Wi-Fi를 같이 쓰므로 끊김이 잦으면 카메라를 끕니다.')]),
    card('bank', '보조배터리와 USB-TTL 케이블 (카메라 전원)', BANK, [
        ('생김새', '138 × 68 × 10mm, 115g, USB-A 출력. USB-TTL 케이블은 한쪽이 USB-A, 다른 쪽이 암 점퍼 4가닥.'),
        ('꽂는 곳', '케이블 USB-A 끝을 보조배터리에, 빨강·검정 암 끝을 ESP32-CAM 5V·GND에. 초록·흰은 주행 때 비우고 끝을 테이프로 감습니다.'),
        ('차에서 자리', PROP + '판 앞쪽 끝 위에 눕히고(차 앞 끝에서 −2~136mm, 가운데에서 오른쪽 18mm ~ 왼쪽 50mm, 높이 86~96mm), 그 위에 AA 홀더를 올립니다. 오른쪽 가장자리의 앞 램프 선 묶음은 비워 둡니다. 충전하거나 건전지를 갈 때 빼야 하므로 둘을 고무줄로 묶어 고정합니다.'),
        ('확인', '덮개를 씌울 때 보닛 안쪽에 닿지 않는지 봅니다. 닿으면 보조배터리를 판 위 다른 평평한 곳으로 옮깁니다.')]),
    card('aa', 'AA 건전지 홀더 (UNO 전원)', AA, [
        ('생김새', 'AA 6개가 들어가는 검은 통, 9V, 끝에 5.5 × 2.1mm 원형 DC 플러그.'),
        ('꽂는 곳', 'DC 플러그를 UNO의 원형 전원 단자(USB 단자 옆)에 꽂습니다. 이때 노트북 USB 선은 뽑습니다.'),
        ('차에서 자리', PROP + '판 앞쪽 끝의 보조배터리 위에 겹쳐 눕힙니다(차 앞 끝에서 40~133mm, 가운데에서 오른쪽 10mm ~ 왼쪽 48mm, 높이 96~112mm). 앞쪽은 보닛이 낮아 비워 둡니다. 판 아래는 리포와 ESC로 차 있습니다.'),
        ('확인', '플러그 선이 판 오른쪽 가장자리를 따라 UNO 전원 단자까지 약 25cm 닿아야 합니다. 흔한 6칸 홀더의 선은 12~15cm라 모자랄 가능성이 큽니다. 받으면 재고, 모자라면 5.5 × 2.1mm DC 연장선(수-암, 30cm 정도)을 사이에 꽂습니다: 판 위 UNO 가까이에는 홀더를 놓을 빈자리가 없습니다. 9V를 5V로 낮추는 부품이 열을 내므로(0.25A에서 약 1.2W) UNO 위는 막지 않습니다.')]),
    card('sonar', '앞 초음파 HC-SR04', SONAR, [
        ('생김새', '1단계 뒤 초음파와 같은 부품. 둥근 원통 2개(T, R), 핀 4개(VCC, Trig, Echo, Gnd).'),
        ('꽂는 곳', f'VCC {wire("c16")} · Trig {wire("c13")}(뒤 초음파와 D8을 같이 씀) · Echo → UNO D12 소켓에 바로 · Gnd → 앞 레일 띠의 − 줄 빈 구멍. '
                  '앞으로 가는 3가닥(VCC, Trig, Echo)은 약 42cm라 수-암 두 개를 이어 씁니다: 브레드보드나 소켓에 꽂은 선의 암 끝에 다음 선의 수 끝을 꽂고 테이프로 감습니다. '
                  '1단계 앞 선 묶음(판 오른쪽 가장자리)에 같이 묶고, 두 개로 모자라면 하나 더 잇습니다.'),
        ('차에서 자리', '덮개 앞면의 16.5mm 구멍 2개(가운데에서 좌우 13mm, 높이 69mm)에 원통을 안쪽에서 끼웁니다. ' + PROP + '핀이 아래를 보게 뒤집어 붙입니다: 위를 보면 핀과 선이 바로 위의 카메라 렌즈에 닿습니다.'),
        ('확인', '앞 레일 띠가 구멍 위쪽 4mm를 가리므로, 앞 띠를 구멍 아래(바닥에서 51~60mm)로 내리고 앞 LED 4개의 짧은 다리는 암 점퍼로 띠에 잇습니다(덮개 설명서). 앞 1m 안에 손을 대면 프로그램의 앞 거리 값이 바뀌어야 합니다.')]),
    card('tcrt', 'TCRT5000 바퀴 속도', TCRT, [
        ('생김새', '검은 센서 머리(적외선 LED와 수광부), 파란 감도 조절기, 핀 4개(VCC, GND, D0, A0). 주문한 SZH-CH027은 상품 사진에 핀이 3개(VCC, GND, D0)로 나옵니다.'),
        ('꽂는 곳', f'VCC {wire("e16")} · GND {wire("j16")} · D0(또는 OUT) → UNO D2 소켓에 바로 · A0가 있으면 비웁니다.'),
        ('차에서 자리', PROP + '왼쪽 뒷바퀴 안쪽 면에서 약 3mm(2~10mm 안), 바퀴 축 바로 위(높이 45~59mm). 판 왼쪽 가장자리 아래에 두꺼운 종이나 MDF로 ㄱ자 받침을 붙여 매답니다. 바퀴 안쪽 면의 센서 높이에 흰 테이프 표시를 하나 붙입니다(스케치는 한 바퀴에 표시 1개, 220mm로 셈).'),
        ('확인', '바퀴를 손으로 천천히 돌리면 흰 표시가 지날 때 모듈의 작은 불이 켜져야 합니다. 안 켜지면 감도 조절기를 돌립니다. settings.h의 HAS_WHEEL_SPEED를 true로 바꿔 올립니다.')]),
    card('bx100', 'BX100 리포 경보기', BX100, [
        ('생김새', '40 × 25 × 11mm, 숫자 표시창과 부저, 한쪽 끝에 핀 줄(−, 1~8).'),
        ('꽂는 곳', '리포 배터리의 밸런스 플러그(2S: 선 3가닥)를 꽂습니다. 검정(−) 선을 BX100의 − 표시 핀에 맞춥니다. 리포 주 전원선은 건드리지 않습니다.'),
        ('차에서 자리', PROP + '덮개 왼쪽 옆판(투명 아크릴) 안쪽, 앞뒤 바퀴 사이(차 앞 끝에서 200~240mm, 높이 95~120mm)에 표시창이 밖을 보게 붙입니다. 덮개를 씌워도 숫자가 보이고 소리가 들립니다.'),
        ('확인', '꽂으면 확인음과 함께 셀 전압이 차례로 나옵니다. 경보는 셀당 3.5V. 다 쓰면 반드시 뽑습니다(꽂혀 있으면 배터리를 계속 씁니다). BX100에는 선이 없으므로, 판 아래 배터리의 밸런스 선이 이 자리까지 약 10cm 닿아야 합니다. 모자라면 판 왼쪽 가장자리 아래 배터리 가까이에 붙입니다(덮개 밖에서 숫자는 안 보이고 소리는 들립니다).')]),
    card('cap', '470µF 콘덴서', CAP, [
        ('생김새', '검은 원통, 긴 다리가 +, 밝은 띠 쪽 짧은 다리가 −.'),
        ('꽂는 곳', '470µF가 오기 전에는 100µF를 그대로 둡니다(서보 전원 줄은 1단계와 같음). 오면 100µF를 빼고 같은 구멍에 꽂습니다: 긴 다리(+) j13, 짧은 다리(−) j14. 다리를 왼쪽으로 구부려 몸통을 같은 자리에 세웁니다.'),
        ('차에서 자리', '미니 브레드보드 위, 100µF가 있던 자리.'),
        ('확인', '+와 −가 바뀌면 콘덴서가 터질 수 있습니다. 꽂은 뒤 띠 쪽 다리가 j14에 있는지 다시 봅니다.')]),
]

PLACES = [
    ('HC-06', '판 위 LCD 받침과 UNO 사이, 차 앞 끝에서 180~217mm', '핀이 UNO 쪽'),
    ('ESP32-CAM', '렌즈를 앞면 10mm 구멍(높이 85mm)에, 보드는 앞면에서 약 16mm 안쪽', '보드 가로'),
    ('보조배터리', '판 앞쪽 끝 위, 차 앞 끝에서 −2~136mm, 높이 86~96mm', '선 묶음 쪽(오른쪽) 비움'),
    ('AA 홀더', '보조배터리 위, 차 앞 끝에서 40~133mm, 높이 96~112mm', '둘을 고무줄로 묶음'),
    ('앞 초음파', '덮개 앞면 구멍 2개, 원통 중심 높이 69mm, 좌우 13mm', '핀 아래로'),
    ('TCRT5000', '왼쪽 뒷바퀴 안쪽 면에서 약 3mm, 바퀴 축 바로 위 높이 45~59mm', 'ㄱ자 받침'),
    ('BX100', '왼쪽 옆판 안쪽, 차 앞 끝에서 200~240mm', '표시창이 밖'),
    ('앞 GND 레일 띠', '바닥에서 51~60mm(1단계 73~82mm에서 내림)', '앞 LED 4개 짧은 다리는 암 점퍼로'),
]

MOVES = [
    ('aa sonar', f'{wire("b16")} 뒤 초음파 VCC 선을 c10에서 b16으로 옮기고, c10에는 수-수 점퍼 c10 → a16을 꽂습니다(5V 둘째 줄 a16~e16).',
     '뒤 초음파 VCC 선을 b16에서 c10으로 되돌리고, c10 → a16 점퍼를 뺍니다.'),
    ('aa', f'{wire("h16")} LCD GND 선을 d14에서 h16으로 옮기고, d14에는 수-수 점퍼 d14 → g16을 꽂습니다(GND 둘째 줄 f16~j16).',
     'LCD GND 선을 h16에서 d14로 되돌리고, d14 → g16 점퍼를 뺍니다.'),
    ('sonar', f'뒤 초음파 Trig 선을 UNO D8 소켓에서 빼 b13에 꽂습니다({wire("b13")}). D8 소켓에는 새 선 {wire("a13")}(D8 → a13)을 꽂습니다. 두 초음파가 D8을 같이 씁니다.',
     f'뒤 초음파 Trig 선을 b13에서 빼 UNO D8 소켓에 꽂고, 새 선 {wire("a13")}(D8 → a13)을 뺍니다.'),
    ('cap', '470µF가 오면 100µF를 빼고 같은 구멍 j13·j14에 470µF를 꽂습니다. 오기 전에는 100µF를 그대로 둡니다(서보 전원 줄은 1단계와 같음).',
     '100µF를 j13·j14에 다시 꽂습니다(470µF가 오기 전에는 100µF가 그대로 있습니다).'),
    ('sonar', '앞 레일 띠를 바닥에서 51~60mm로 내립니다(덮개를 쓸 때). 앞 LED 4개의 짧은 다리는 암 점퍼로 띠에 잇습니다.',
     '앞 레일 띠를 1단계 높이(바닥에서 73~82mm)로 되돌리고, 암 점퍼를 빼 짧은 다리를 1단계처럼 띠에 꽂습니다.'),
]

# Each step: text, the checks (one line each), how to roll the step back at once, the modules it belongs to (the module
# pages take their steps from here), and the slot that the module pages fill with the module's own items.
ORDER = [
    ('충전: 리포(LBC-010 + 12V 어댑터, 흰 밸런스 플러그를 2S 칸)와 보조배터리. 다른 단계와 함께 진행합니다.',
     ['충전 전에 BX100으로 셀 전압을 봅니다. 셀당 3.0V 아래거나 부풀었으면 충전하지 않습니다. 초록불이면 뽑습니다.'],
     '없음. 충전은 언제든 충전기를 뽑으면 멈춥니다.', 'bx100', ''),
    ('HC-06 속도를 115200bps로 바꿉니다(차에 달기 전, <a href="#pt2-hc06">HC-06 카드</a>): USB-TTL 케이블 빨강 → VCC, 검정 → GND, 초록(TXD) → RXD, 흰(RXD) → TXD. 노트북에서 9600bps 시리얼 창(줄 끝 없음)을 열고 <code>AT</code>, <code>AT+BAUD8</code>를 보냅니다.',
     ['<code>AT</code> → OK, <code>AT+BAUD8</code> → OK115200 (자세히는 <code>software/WheelMonitor/README.md</code>의 "HC-06 setup").',
      '차에 달기 전에 블루투스를 시험합니다: HC-06을 USB-TTL 케이블에 그대로 둔 채 노트북과 페어링하고(PIN 1234), 블루투스 직렬 포트가 생기는지 봅니다(Mac <code>/dev/cu.HC-06</code>…, Windows는 "발신" COM 포트). 그 포트로 보낸 글자가 USB-TTL 포트(115200)에 도착하면 됩니다.'],
     '차는 그대로입니다. 되돌리려면 <code>AT+BAUD4</code>를 보내 9600으로 돌립니다. 차 코드는 115200이 필요하므로 9600인 채로는 "아직 차에 달 수 없는 상태"일 뿐입니다.', 'bt', ''),
    ('ESP32-CAM에 프로그램을 올립니다(<a href="#pt2-cam">ESP32-CAM 카드</a>): 같은 케이블로 빨강 → 5V, 검정 → GND, 초록 → U0R, 흰 → U0T, IO0 → GND 점퍼를 꽂고 RST를 누른 뒤, Arduino IDE에서 rc_cam을 올립니다(보드 AI Thinker ESP32-CAM). 끝나면 IO0 점퍼를 빼고 RST를 누릅니다.',
     ['Wi-Fi 목록에 RC-CAM이 보입니다. 접속(rccar1234)한 뒤 브라우저에서 <code>http://192.168.4.1</code>을 열면 영상이 나옵니다(휴대폰으로 열어도 됩니다).'],
     '차와 이어져 있지 않은 단계라, 케이블을 뽑으면 차는 그대로입니다. 잘못 올렸으면 프로그램을 다시 올리는 것이 유일한 방법입니다.', 'cam', ''),
    ('카메라를 보조배터리로 켭니다(<a href="#pt2-bank">보조배터리 카드</a>): 케이블을 노트북에서 뽑고 USB 끝을 보조배터리에 꽂습니다. ESP32-CAM에는 빨강 → 5V, 검정 → GND만 꽂고(초록·흰은 비우고 끝을 테이프로 감쌈, IO0 점퍼는 뺌) 켭니다. 노트북 RC Cockpit의 카메라 페이지에서 "카메라 켜기"를 누르고, "RC-CAM Wi-Fi에 연결" 단추로 접속합니다. 노트북이 지금 쓰는 네트워크를 떠나 인터넷이 끊기므로, 먼저 휴대폰으로 <code>http://192.168.4.1/</code>을 열어 영상을 볼 수 있습니다(영상은 한 화면에서만 봅니다).',
     ['RC Cockpit의 카메라 페이지에 영상이 나옵니다.'],
     '케이블을 보조배터리에서 뽑으면 카메라가 꺼지고 차는 그대로입니다. 노트북은 원래 Wi-Fi를 다시 고르면 인터넷이 돌아옵니다.', 'cam', ''),
    ('아래 <a href="#stage2-moves">"1단계에서 바뀌는 것"</a>을 합니다.',
     ['USB로 켜서 1단계 점검(LCD, 뒤 초음파, 램프)이 그대로 되는지 봅니다.'],
     '옮긴 선을 1단계 구멍으로 되돌립니다. 아래 각 항목의 "되돌리기"를 하면 1단계 배선이 1단계 그림과 같아집니다.', '', 'moves'),
    ('저항 2개(1kΩ f17 → e17, 2kΩ d17 → f16), 새 선 35~44번, UNO 소켓에 바로 가는 선(D2 TCRT, D12 앞 Echo), 앞 초음파 Gnd(앞 띠)를 꽂습니다(<a href="#stage2-board">브레드보드 그림</a>). D0의 HC-06 TXD는 아직 꽂지 않습니다.',
     ['13·16·17줄은 왼쪽(a~e)과 오른쪽(f~j)이 다른 선이라, 반대쪽에 꽂지 않았는지 봅니다.'],
     '새로 꽂은 선, 저항 2개, 바로 꽂은 선을 뽑습니다. 1단계 회로는 이것들을 쓰지 않으므로 그대로 동작합니다.', '', 'wires'),
    ('2단계 코드를 올립니다: <code>rc_car_stage2.zip</code>의 rc_car(또는 settings.h에서 HAS_FRONT_SONAR, HAS_WHEEL_SPEED를 true로)를 USB로 올립니다.',
     ['시리얼 모니터(115200)에 <code>#RC-CAR ... front=1 speed=1</code>, <code>#front sonar: ok</code>가 나옵니다.'],
     '1단계 코드를 다시 올립니다: <a href="#code">1단계 코드의 <code>rc_car.zip</code></a>(1단계 설정 스케치)을 올리거나, settings.h에서 HAS_FRONT_SONAR, HAS_WHEEL_SPEED를 false로 바꿉니다. 올리는 동안은 D0의 HC-06 TXD 선을 뽑아 둡니다.', 'bt sonar tcrt', ''),
    ('블루투스로 바꿉니다(<a href="#pt2-aa">AA 홀더 카드</a>): USB를 뽑고, D0에 HC-06 TXD 선을 꽂고, AA 플러그를 UNO에 꽂습니다. 노트북 블루투스에서 HC-06을 추가하고(PIN 1234), RC Cockpit에서 포트를 고릅니다(Mac <code>/dev/cu.HC-06</code>, Windows는 블루투스 COM 포트 중 "발신"). HC-06 TXD가 D0에 꽂혀 있는 동안은 HC-06이 D0를 USB 칩의 1kΩ 선보다 세게 잡으므로, 노트북 → 차 조종은 USB로 차에 닿지 않고 블루투스로만 됩니다(차 → 노트북 데이터는 USB로도 보입니다).',
     ['HC-06 불이 깜빡임에서 계속 켜짐으로 바뀌고, 부저의 연결 끊김 소리와 비상등이 멈춥니다.'],
     'D0의 HC-06 TXD 선과 DC 단자의 AA 플러그를 뽑고 USB를 꽂습니다. RC Cockpit에서 USB 포트를 다시 고릅니다(Mac <code>/dev/cu.usbmodem…</code>, Windows COM).', 'bt aa', ''),
    ('센서를 확인합니다(<a href="#pt2-sonar">앞 초음파</a>, <a href="#pt2-tcrt">TCRT5000</a>): 앞 초음파 30cm 앞에 손을 대고, 뒷바퀴의 흰 표시를 손으로 돌립니다.',
     ['RC Cockpit에서 앞 거리 값이 바뀌고, 흰 표시가 지날 때 TCRT 신호 불이 깜빡이며 바퀴 속도가 0에서 바뀝니다. 안 되면 아래 <a href="#stage2-check">2단계 점검</a>.'],
     '앞 초음파와 TCRT5000은 화면 표시와 센서 오류 상태에만 쓰이고 주행을 막지 않으므로, 안 되는 센서는 뽑아 두어도 차는 달립니다. 깨끗이 되돌리려면 1단계 코드를 올립니다.', 'sonar tcrt', ''),
    ('나머지 부품(<a href="#pt2-bx100">BX100</a>, 앞 레일 띠 등)을 아래 <a href="#stage2-places">"차에서 자리"</a>에 붙입니다.',
     [], 'BX100은 리포의 밸런스 플러그에서 뽑습니다. 붙인 부품은 떼어도 1단계 회로에는 영향이 없습니다.', 'bx100', ''),
    ('켜는 순서: 바퀴 띄우기 → AA 플러그, 카메라 케이블 연결 → 리포 연결(BX100 확인음) → ESC 스위치. 끌 때는 반대 순서로, 리포와 BX100은 반드시 뽑습니다.',
     [], '끄는 순서(켜는 순서의 반대)로 끕니다.', '', ''),
]

RECEIVED = [
    ('12500006', '1602 I2C LCD', '1', '운전석 글자 화면(1단계와 같은 부품)', '뒷면 I2C 기판 핀 4개(GND, VCC, SDA, SCL). 1단계 LCD가 잘 되면 예비로 둡니다.'),
    ('1076851', '초음파 HC-SR04', '1', '앞 장애물 거리', '원통 2개, 핀 4개(VCC, Trig, Echo, Gnd). 2단계 코드를 올린 뒤 30cm 앞에 손을 대면 앞 거리가 바뀝니다.'),
    ('1362013', 'TCRT5000 적외선 센서', '1', '바퀴 속도', '핀이 3개(VCC, GND, D0)일 수 있습니다. 출력 핀(D0 또는 OUT)을 D2에. 켜고 흰 종이를 1cm 앞에 대면 신호 불이 켜집니다.'),
    ('1278220', 'HC-06 블루투스', '1', '무선 조종', '핀 4개(VCC, GND, TXD, RXD). 켜면 빨간 불이 빠르게 깜빡입니다. 차에 달기 전에 115200bps로 바꿉니다.'),
    ('1321195', '점퍼 수-암 40가닥', '1', '모듈 연결', '한쪽 핀, 한쪽 구멍. 2단계에 18가닥 씁니다.'),
    ('1321192', '점퍼 암-암 40가닥', '1', 'LED·모듈 연결', '양쪽 구멍.'),
    ('1340', '470µF 16V 콘덴서', '2', '서보 전원 안정', '오기 전까지 1단계 100µF를 그대로 둡니다. 오면 같은 구멍 j13·j14에 바꿔 꽂습니다(띠 쪽 다리가 j14).'),
    ('16080818', 'BX100 리포 경보기', '1', '리포 셀 전압 표시와 경보', '밸런스 플러그를 꽂으면 셀 전압이 나옵니다(검정 선이 − 핀). 다 쓰면 뽑습니다.'),
    ('12784863', 'AA 6개 9V 홀더', '1', '2단계 UNO 전원', '건전지를 넣고 플러그를 UNO 원형 단자에 꽂으면 초록 ON 불. 선이 UNO까지 약 25cm 닿는지 잽니다.'),
    ('14121232', 'ESP32-CAM', '1', '앞 카메라(자체 Wi-Fi)', '카메라가 따로 오면 걸쇠를 올리고 리본을 끝까지 넣은 뒤 내립니다. 프로그램을 올리면 Wi-Fi RC-CAM이 보입니다. 보드의 microSD 슬롯에 카드는 필요 없습니다.'),
    ('1164522', 'USB-TTL 케이블', '1', '카메라 프로그램 올리기·전원, HC-06 설정', '노트북에 꽂으면 직렬 포트가 생깁니다(Mac /dev/cu.usbserial…, Windows COM). 선: 빨강 5V, 검정 GND, 초록 TXD, 흰 RXD(케이블 표시가 우선).'),
    ('12539590', '보조배터리 5000mAh', '1', '카메라 전원', '시연 전에 완충합니다.'),
    ('2764', 'AA 건전지 4개입', '3(12개)', '홀더용', '일회용 알카라인이라 충전하지 않습니다. 6개는 조립·점검용, 새 6개는 시연 직전에.'),
    ('24383', '리포 충전기 LBC-010', '1', '차 리포 충전', '12V 어댑터를 꽂고 리포의 흰 밸런스 플러그를 2S 칸에. 빈 배터리는 4~4.5시간, 초록불이면 뽑습니다. 사람이 있을 때만, 타일이나 금속 쟁반 위에서.'),
    ('15834962', '12V 2.5A 어댑터', '1', '충전기 전원', '5.5 × 2.5mm 플러그가 충전기에 맞는지.'),
]

RECEIVED_CSS = """<style>
#stage2 .recv{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px;margin:10px 0}
#stage2 .recv figure{margin:0;background:#fff;color:#151a22;border:1px solid var(--line);border-radius:10px;padding:8px;font-size:14px}
#stage2 .recv img{width:100%;height:130px;object-fit:contain;display:block}
#stage2 .recv figcaption{margin-top:6px}#stage2 .recv figcaption p{margin:3px 0;max-width:none}
#stage2 .recv a{color:#1f56b0}
#stage2 .ck2{color:var(--mute);font-size:15px}
#stage2 .pts{grid-template-columns:1fr}
#stage2 .pt .figs>.board{flex:0 1 380px}#stage2 .pt .figs>.phs{flex:1 1 300px;align-content:flex-start}
</style>"""


# Published pages of one module each (module_pages.py), in build order; module_urls.json holds their addresses.
MODULE_PAGES = [('bt', 'HC-06 블루투스'), ('cam', 'ESP32-CAM 카메라'), ('aa', 'AA 9V 전원'), ('sonar', '앞 초음파'),
                ('tcrt', 'TCRT5000'), ('bx100', 'BX100'), ('cap', '470µF')]


def module_links():
    urls = json.loads((Path(__file__).parent / 'module_urls.json').read_text(encoding='utf-8'))
    links = ' · '.join(f'<a href="{urls[m]}">{name}</a>' for m, name in MODULE_PAGES if m in urls)
    return f'<p><b>부품 하나만 따로 보는 페이지</b> (생김새, 원리, 배선, 꽂는 방법, 배치, 확인): {links}</p>'


def received():
    figs = ''.join(
        f'<figure><img src="photos/order-{n:02d}.jpg" alt="{name}" loading="lazy"><figcaption>'
        f'<p><b>{n}. {name} ×{qty}</b></p><p>쓰임: {use}</p><p>받으면 확인: {check}</p>'
        f'<p><a href="https://www.devicemart.co.kr/goods/view?no={no}">상품 페이지</a></p></figcaption></figure>'
        for n, (no, name, qty, use, check) in enumerate(RECEIVED, 1))
    return (f'<h3 id="stage2-received">받은 부품 확인 (디바이스마트 주문 15가지)</h3>'
            f'<p>사진은 판매처 상품 사진입니다. 받은 실물은 색이나 핀 모양이 조금 다를 수 있습니다.</p><div class="recv">{figs}</div>')


def order_item(step, checks, undo, mods, slot):
    lines = ''.join(f'<br><span class="ck2">확인: {c}</span>' for c in checks) + f'<br><span class="ck2">되돌리기: {undo}</span>'
    return f'<li data-mod="{mods}" data-slot="{slot}">{step}{lines}</li>'



# 3D views that start on "2단계 회로 강조" (design/src/model3d.js STAGES): what stage 2 adds or moves solid, the rest dimmed.
VIEW3D_TEXT = ('위 그림처럼 2단계에 새로 꽂거나 옮기는 것(선, 저항, 점퍼, 콘덴서, 새 부품)만 진하게, 1단계 그대로인 것은 흐리게 보입니다. '
               '끌면 돌아가고, 마우스 휠이나 두 손가락 벌리기로 확대합니다. 부품이나 선을 누르면 아래 줄에 이름과 꽂는 곳이 나오고, '
               '빈 곳을 누르면 다시 2단계만 진하게 돌아옵니다. 단계 단추로 1단계나 2단계 전체도 봅니다. 모델은 위 "{}"의 2단계와 같고, 어림한 것도 그 설명과 같습니다.')


def view3d(sid, scene, title, twin):
    return (f'<section class="m3d" id="{sid}" data-scene="{scene}" data-stage-start="2hl"><h3>{title}</h3>'
            f'<p>{VIEW3D_TEXT.format(twin)}</p><div class="m3slot"></div></section>')


W2 = ('<div class="board hscroll"><figure><svg id="w2" role="img" aria-label="2단계 핀 배선도: 1단계에 HC-06, TCRT5000, 앞 초음파, AA 전원 추가"></svg>'
      '<figcaption><span class="swipe">그림은 옆으로 밀어 봅니다. </span>점선 테두리가 새로 붙는 부품입니다. 선 색은 1단계 핀 배선도와 같습니다.</figcaption></figure></div>')

POWER = """<h3>전원 구조 (세 갈래, 서로 + 선을 잇지 않음)</h3>
<div class="flow" data-mod="aa"><span style="--c:var(--rd)">AA 건전지 6개 (9V)</span><i>→</i><span>DC 플러그</span><i>→</i><span>UNO 원형 전원 단자</span><i>→</i><span>로직 5V 줄: LED, 초음파 2, HC-06, LCD, TCRT (0.25A 이하)</span></div>
<div class="flow" data-mod="cam"><span style="--c:var(--rd)">보조배터리 5000mAh</span><i>→</i><span>USB-TTL 케이블 빨강·검정</span><i>→</i><span>ESP32-CAM 5V·GND</span></div>
<div class="flow" data-mod="cap"><span style="--c:var(--or)">ESC BEC 5.6V</span><i>→</i><span>서보 + 줄</span><i>→</i><span>조향 서보, 와이퍼, 470µF</span></div>
<div class="flow" data-mod="bx100"><span style="--c:var(--gn)">2S 리포</span><i>→</i><span>ESC</span><i>→</i><span>모터</span><i>　밸런스 플러그</i><i>→</i><span style="--c:var(--or)">BX100 경보기 (3.5V/셀)</span></div>
<p>리포 배터리 선은 건드리지 않습니다. 9V를 5V로 낮추는 부품이 남는 전압을 열로 버리므로(0.25A에서 약 1.2W) 전조등은 평소 40% 밝기, UNO 위는 막지 않습니다.</p>"""

RULES = """<h3>2단계 규칙</h3>
<ol>
<li>HC-06은 차에 달기 전에 AT 명령으로 115200bps로 바꿉니다(기본 9600은 통신량이 빠듯합니다). 아두이노 TX → HC-06 RX 선에 키트의 1kΩ와 2kΩ로 분압을 넣습니다.</li>
<li>초음파 2개는 Trig를 D8 하나로 같이 쓰고, Echo는 앞 D12, 뒤 D11입니다. 한 번에 하나씩 잽니다.</li>
<li>카메라는 먼저 USB-TTL 케이블을 노트북에 꽂아 프로그램을 올리고(IO0을 GND에 잇고 리셋), 주행 때는 같은 케이블을 보조배터리에 꽂고 빨강·검정만 연결합니다.</li>
<li>업로드할 때는 D0 소켓의 HC-06 TXD 선을 뽑고 USB 선을 꽂습니다(D0/D1을 같이 씀). 다 올리면 USB를 뽑고 TXD 선을 다시 꽂습니다.</li>
<li>켜는 순서: 바퀴 띄우기 → AA 플러그, 카메라 케이블 연결 → 리포 연결(BX100 확인음) → ESC 스위치. 끌 때는 반대 순서로, 리포와 BX100은 반드시 뽑습니다(BX100은 꽂혀 있으면 배터리를 계속 씁니다).</li>
</ol>"""


def section(mini2, legend2, shield2):
    css = CSS.replace('#stage1-parts', '#stage2').split('\n')
    css = '\n'.join(line for line in css if not line.startswith('#pt-'))
    places = ''.join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>' for a, b, c in PLACES)
    return '\n'.join([
        css,
        RECEIVED_CSS,
        received(),
        '<h3 id="stage2-order">2단계 꽂고 확인하는 순서</h3>',
        '<p>아래 설명은 이 순서대로 모았습니다. 단계 안의 링크가 그 설명으로 갑니다.</p>',
        '<ol>' + ''.join(order_item(*item) for item in ORDER) + '</ol>',
        module_links(),
        '<h3 id="stage2-parts">2단계 부품별 모양, 꽂는 곳, 자리</h3>',
        '<p>부품 그림은 흔한 모양으로 그렸습니다. 받은 부품의 핀 이름은 보드에 인쇄된 이름을 따릅니다. ' + PROP + '표시는 아직 실물이 없어 이 페이지가 덮개 설명서의 조건(<code>docs/RC-car-body-brief.md</code>)과 치수로 정한 자리이므로, 받으면 실물에 대어 확인합니다. 자리는 아래 "2단계 배선 3D"에도 그렸습니다.</p>',
        '<div class="pts">', *CARDS, '</div>',
        '<h3 id="stage2-wiring">2단계 배선: 바뀌는 것, 꽂는 곳, 새 선</h3>',
        W2,
        '<div class="note" id="stage2-moves"><b>1단계에서 바뀌는 것</b> (이것만 바꾸고 나머지 1단계 선은 그대로)<ol>'
        + ''.join(f'<li data-mod="{m}">{x}<br><span class="ck2">되돌리기: {u}</span></li>' for m, x, u in MOVES) + '</ol>5V 줄(a~e 10)과 GND 줄(a~e 14)은 1단계에서 다섯 구멍이 다 차 있어, 한 구멍씩 비워 점퍼로 새 줄을 만듭니다. 옮긴 선은 번호가 그대로입니다.</div>',
        '<h3 id="stage2-board">브레드보드 꽂는 위치 (2단계)</h3>',
        '<p>1단계 그림과 같은 브레드보드입니다. 진하게 그린 것이 2단계에 새로 꽂거나 옮기는 것이고, 흐린 것은 1단계 그대로입니다. 새 줄: a~e 13 = Trig 나눔(D8), a~e 16 = 5V 둘째 줄, f~j 16 = GND 둘째 줄, a~e 17 = HC-06 RXD(3.3V), f~j 17 = UNO D1.</p>',
        f'<div class="board real hscroll"><figure>{mini2}<figcaption><span class="swipe">그림은 옆으로 밀어 봅니다. </span>번호 동그라미의 색 규칙은 1단계와 같고, 보라 = 블루투스 통신(D1). 저항 아래 글자는 저항값: 1kΩ(갈색 검정 빨강), 2kΩ(빨강 검정 빨강). 콘덴서는 470µF.</figcaption></figure></div>',
        '<h3>쉴드 위에서 본 모습 (2단계)</h3>',
        f'<div class="board real hscroll"><figure>{shield2}<figcaption><span class="swipe">그림은 옆으로 밀어 봅니다. </span>1단계 쉴드 그림과 같은 방향(USB 왼쪽). 바뀌는 소켓: D8 ← 35번(a13), D1 ← 44번(j17), D0 ← HC-06 TXD, D2 ← TCRT5000 D0, D12 ← 앞 초음파 Echo. 주황 점선 = AA 플러그를 꽂는 원형 전원 단자.</figcaption></figure></div>',
        '<p><b>2단계 새 선</b> (35~44번, 색은 번호 동그라미 규칙)</p>', legend2,
        '<p><b>UNO 핀에 바로 꽂는 2단계 선:</b> D0 ← HC-06 TXD · D2 ← TCRT5000 D0 · D12 ← 앞 초음파 Echo. 앞 초음파 Gnd는 앞 레일 띠의 − 줄 빈 구멍에 꽂습니다.</p>',
        '<p><b>2단계에 새로 드는 점퍼:</b> 수-암(20cm) 18가닥 = HC-06 4, TCRT5000 3, 앞 초음파 7(앞으로 가는 3가닥은 2개씩 이음, Gnd 1), 앞 LED 짧은 다리 4. 수-수(키트) 4가닥 = c10 → a16, d14 → g16, 35번, 44번. 주문한 수-암 40가닥으로 넉넉합니다. 7·12·36번과 앞 띠 GND 선은 1단계 선을 옮겨 씁니다. 짧은 선(HC-06, TCRT5000)의 남는 길이는 묶어 둡니다.</p>',
        POWER,
        view3d('stage2-board3d', 'board', '2단계 배선 3D: 보드', '보드 3D 상세'),
        view3d('stage2-car3d', 'car', '2단계 배선 3D: 차', '차 3D 보기'),
        RULES,
        cam_template(), cam_upload_template(), bx100_template(),
        '<h3 id="stage2-places">차에서 자리 (한눈에)</h3>',
        '<table><thead><tr><th>부품</th><th>자리</th><th>방향·고정</th></tr></thead><tbody>' + places + '</tbody></table>',
    ])


if __name__ == '__main__':
    mini2, legend2, shield2 = open(sys.argv[1], encoding='utf-8').read().split('\n@@SPLIT@@\n')[4:7]
    open(sys.argv[2], 'w', encoding='utf-8').write(section(mini2, legend2, shield2))
