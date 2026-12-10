# Stage 1 parts section for design/index.html: what each part looks like, which way round it goes,
# where it plugs (holes and wire numbers from bb.py, rail strips from rail.py) and where it sits on the car.
# Usage: parts.py SECTION_OUT SNIPPET_OUT. The snippet runs inside the page's main script block, after
# the stage 1 check code, where pick() exists.
# Placement facts come from docs/RC-car-body-brief.md (sections 4-8)
# and the stage 1 section of design/index.html. Where they leave a chassis-side placement open, the page
# proposes one (marked 제안, with its reason); spots in the body follow what the body maker builds.
import sys
from bb import BADGE, H, LEFT, POT_PINS, POT_SIDE, RES, RIGHT, WIRES
from rail import FRONT, REAR, assign as rail_assign, order as rail_order
import shapes

INK, MUTE = '#151a22', '#5b6472'
BAND = {'검정': '#151515', '갈색': '#7a4a1e', '빨강': '#d9363e', '주황': '#e8820c', '금색': '#c9a24a'}


# ---- small HTML helpers --------------------------------------------------------------------------
def wire(hole):
    """Numbered badge plus hole name, as in the list "번호별로 꽂는 것"."""
    return f'<span class="wn" style="--c:{BADGE[H[hole][0]]}">{WIRES[hole]}</span><b>{hole}</b>'


def sw(name):
    return f'<i class="sw" style="--c:{BAND[name]}"></i>{name}'


LOC = {  # photo marker letter -> (colour, marker centre, spot the leader points at or None, legend text)
    'A': ('#d9363e', (150, 610), None,
          '덮개 앞면 안쪽: 전조등 2(안쪽 구멍), 앞 깜빡이 2(바깥 구멍), 그 바로 아래 앞 GND 레일 띠 1개(통째로, 양면테이프).'),
    'B': ('#e8820c', (1480, 520), (1450, 440),
          '덮개 뒷면 안쪽: 뒤 깜빡이 2(바깥 구멍), 미등(브레이크) 2(안쪽 새 구멍), 후진등 1(아래 오른쪽), 가운데 열린 곳 앞을 가로지르는 뒤 GND 레일 띠 1개(통째로, 양면테이프), 부저(− 다리를 뒤 띠에).'),
    'C': ('#2f6fd6', (1400, 330), (1300, 395),
          '판 뒤 끝 너머 받침 위 가운데: 뒤 초음파 HC-SR04를 키트 아크릴 홀더째 세움. 원통이 차 뒤를 향하고 수평.'),
    'D': ('#1f9d55', (1080, 150), (1080, 240),
          'UNO + 프로토 쉴드 + 미니 브레드보드(판 뒤쪽 황동 기둥 위, 이미 고정): 저항 11개, 100µF.'),
    'E': ('#c9a000', (760, 300), (760, 400),
          '판 위, 조도 센서 기둥보다 앞(차 앞 끝에서 약 117~197mm): LCD를 화면이 위로 가게 눕혀 덮개 앞유리의 창 바로 아래, 받침 위에.'),
    'F': ('#7d4cc2', (520, 640), (640, 430),
          '판 아래: 리포 배터리와 ESC. 원래 자리 그대로 둡니다.'),
    'G': ('#5b6472', (1240, 560), (1250, 330),
          'UNO 뒤쪽 USB 단자: 노트북 USB 선(키트에 든 선). 판 뒤 끝에서 아래로 꺾어 덮개 뒷면 열린 곳 아래쪽으로 빼고, 당겨도 UNO 단자에 힘이 가지 않게 섀시 뒤 끝에 한 번 묶습니다.'),
}


PROP = '<span class="tag" style="--c:var(--pu)">제안</span> '
BODY = '덮개 담당 동료가 만든 자리에 맞춥니다.'


def loc(*letters):
    return ' '.join(f'<span class="loc" style="--c:{LOC[k][0]}">{k}</span>' for k in letters)


def go(*picks):
    """Links that select a function in the check section; the href does the scrolling."""
    return '<p class="go">' + ''.join(f'<a href="#stage1-check" data-pick="{i}">{t}</a>' for i, t in picks) + '</p>'


# ---- SVG helpers (fixed colours: the drawings sit on white in both themes, like the board drawings) ----
def svg(w, h, label, body):
    return f'<svg viewBox="-10 -8 {w+20} {h+16}" role="img" aria-label="{label}">{body}</svg>'


def t(x, y, s, size=15, anchor='start', weight=400, fill=INK):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>'


def leg(x1, y1, x2, y2, w=3):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#9aa0a6" stroke-width="{w}" stroke-linecap="round"/>'


def lead(x1, y1, x2, y2, col=MUTE):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="1.5" stroke-dasharray="4 3"/>'


def jumper_end(x, y, col, vertical=True):
    """Female jumper housing (black) with a coloured wire leaving it."""
    if vertical:
        return (f'<line x1="{x}" y1="{y+22}" x2="{x}" y2="{y+46}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>'
                f'<rect x="{x-6}" y="{y}" width="12" height="24" rx="2" fill="#1b1b1b"/>')
    return (f'<line x1="{x+22}" y1="{y}" x2="{x+56}" y2="{y}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>'
            f'<rect x="{x}" y="{y-6}" width="24" height="12" rx="2" fill="#1b1b1b"/>')


def led_glyph(x, y, col, scale=1.0):
    """Side view of a 5 mm LED; (x, y) is the top of the dome. Long leg (+) left, flat rim and short leg (-) right."""
    s = scale
    w, hd = 44 * s, 52 * s
    return (f'<path d="M{x-w/2} {y+hd} V{y+w/2} A{w/2} {w/2} 0 0 1 {x+w/2} {y+w/2} V{y+hd} Z" fill="{col}" stroke="#8a8f96" stroke-width="1.5"/>'
            f'<rect x="{x-w/2-5*s}" y="{y+hd}" width="{w+5*s}" height="{8*s}" fill="{col}" stroke="#8a8f96" stroke-width="1.5"/>'
            + leg(x - 9 * s, y + hd + 8 * s, x - 9 * s, y + hd + 98 * s) + leg(x + 9 * s, y + hd + 8 * s, x + 9 * s, y + hd + 72 * s))


def resistor(x, y, bands):
    """Resistor body centred at (x, y); the last band (tolerance) is set apart."""
    o = leg(x - 56, y, x + 56, y) + f'<rect x="{x-40}" y="{y-13}" width="80" height="26" rx="11" fill="#e6cfa3" stroke="#a88a5a" stroke-width="1.5"/>'
    for i, b in enumerate(bands[:-1]):
        o += f'<rect x="{x-29+i*10}" y="{y-13}" width="6" height="26" fill="{BAND[b]}"/>'
    o += f'<rect x="{x+22}" y="{y-13}" width="6" height="26" fill="{BAND[bands[-1]]}"/>'
    return o


# ---- part drawings (viewBox 320 wide, so labels stay about 14px on a 390px phone) --------------------
def draw_led():
    o = led_glyph(60, 30, '#f4f6f8', 1.2)
    o += t(49, 232, '+', 18, 'middle', 700) + t(75, 200, '−', 18, 'middle', 700)
    for i, (col, lab) in enumerate((('#f4f6f8', '흰 3'), ('#f05a5f', '빨강 2'), ('#f2c200', '노랑 4'))):
        o += led_glyph(158 + i * 62, 14, col, 0.4) + t(158 + i * 62, 90, lab, 14, 'middle', 700)
    o += lead(95, 100, 124, 130) + t(128, 134, '납작한 쪽 = −', 15, weight=700)
    o += lead(75, 180, 124, 172) + t(128, 168, '짧은 다리 = −', 15, weight=700) + t(128, 186, '→ 레일 띠 − 줄', 14)
    o += lead(49, 218, 124, 216) + t(128, 212, '긴 다리 = +', 15, weight=700) + t(128, 230, '→ 암 점퍼 (14~22번)', 14)
    return svg(320, 244, '5mm LED: 긴 다리가 +, 테두리가 납작한 쪽과 짧은 다리가 −', o)


def draw_led_mount():
    mdf = '#c89f6a'
    o = f'<rect x="70" y="16" width="14" height="60" fill="{mdf}"/><rect x="70" y="100" width="14" height="118" fill="{mdf}"/>'
    o += t(77, 238, '덮개 면', 14, 'middle', fill=MUTE) + t(30, 30, '밖', 15, 'middle', 700, MUTE) + t(116, 30, '안', 15, 'middle', 700, MUTE)
    # LED lying through the hole, dome outside, rim inside
    o += ('<path d="M86 68 H50 A20 20 0 0 1 50 108 H86 Z" fill="#f4f6f8" stroke="#8a8f96" stroke-width="1.5" transform="translate(0 -20)"/>'
          '<rect x="84" y="44" width="8" height="48" fill="#f4f6f8" stroke="#8a8f96" stroke-width="1.5"/>')
    # long leg (+) straight back into a female jumper end; short leg (-) bends down into the strip
    o += leg(92, 60, 150, 60) + jumper_end(150, 60, '#1f9d55', vertical=False)
    o += '<path d="M92 76 H118 V150" fill="none" stroke="#9aa0a6" stroke-width="3" stroke-linecap="round"/>'
    # rail strip on the inner face, below the hole, on double-sided tape
    o += ('<rect x="84" y="150" width="6" height="56" fill="#f2d16b"/>'
          '<rect x="90" y="150" width="52" height="56" rx="4" fill="#f4f2ec" stroke="#cfcac0" stroke-width="1.5"/>'
          '<line x1="96" y1="156" x2="136" y2="156" stroke="#2f6fd6" stroke-width="3"/>'
          '<rect x="114" y="148" width="8" height="10" rx="1.5" fill="#2b2925"/>')
    o += t(150, 86, '긴 다리(+): 끝을 접어', 13, weight=700) + t(150, 102, '끼우고 테이프', 13)
    o += t(130, 126, '짧은 다리(−) → 띠', 13, weight=700)
    o += lead(88, 40, 120, 40) + t(124, 44, '테두리가 구멍에 걸림', 13)
    o += t(150, 178, '레일 띠 − 줄', 13, weight=700) + t(150, 194, '뒷면 양면테이프', 13)
    return svg(320, 248, '덮개 면 단면: LED를 안쪽에서 구멍에 끼우고, 짧은 다리는 바로 아래 레일 띠에', o)


RES_ROWS = [  # value, count, 4-band, 5-band, used in stage 1
    ('330Ω', 9, ('주황', '주황', '갈색', '금색'), ('주황', '주황', '검정', '검정', '갈색'), True),
    ('220Ω', 1, ('빨강', '빨강', '갈색', '금색'), ('빨강', '빨강', '검정', '검정', '갈색'), True),
    ('10kΩ', 1, ('갈색', '검정', '주황', '금색'), ('갈색', '검정', '검정', '빨강', '갈색'), True),
    ('1kΩ', 0, ('갈색', '검정', '빨강', '금색'), ('갈색', '검정', '검정', '갈색', '갈색'), False),
    ('2kΩ', 0, ('빨강', '검정', '빨강', '금색'), ('빨강', '검정', '검정', '갈색', '갈색'), False),
]


def draw_resistors():
    o = t(136, 20, '띠 4개', 14, 'middle', 700, MUTE) + t(262, 20, '띠 5개', 14, 'middle', 700, MUTE)
    for i, (val, n, b4, b5, used) in enumerate(RES_ROWS):
        y = 48 + i * 44 + (30 if not used else 0)
        g = t(0, y + 5, val, 15, weight=700) + resistor(136, y, b4) + resistor(262, y, b5)
        o += g if used else f'<g opacity=".45">{g}</g>'
    o += '<line x1="0" y1="162" x2="320" y2="162" stroke="#cfd4da" stroke-width="1.5"/>' + t(0, 182, '1단계에 안 씀 (키트에 있음)', 13, fill=MUTE)
    return svg(320, 284, '저항 색 띠: 330Ω, 220Ω, 10kΩ (1단계), 1kΩ, 2kΩ (안 씀), 띠 4개짜리와 5개짜리', o)


def draw_buzzer():
    o = '<circle cx="62" cy="74" r="46" fill="#1b1b1b"/><circle cx="62" cy="74" r="6" fill="#444"/>'
    o += t(38, 54, '+', 24, 'middle', 700, '#ffffff') + t(62, 144, '위에서 본 모양', 13, 'middle', fill=MUTE)
    o += '<rect x="168" y="30" width="96" height="46" rx="6" fill="#1b1b1b"/>' + t(182, 50, '+', 18, 'middle', 700, '#ffffff')
    o += leg(190, 76, 190, 164) + leg(242, 76, 242, 144)
    o += t(190, 184, '+', 18, 'middle', 700) + t(242, 164, '−', 18, 'middle', 700)
    o += t(0, 212, '+ (긴 다리) → 29번 선 (j15)', 14) + t(0, 232, '− → 뒤 GND 레일 띠', 14)
    return svg(320, 240, '키트 부저: 윗면 + 표시 쪽 다리가 +', o)


def draw_sonar():
    o = '<rect x="14" y="10" width="292" height="138" rx="6" fill="#dcecf6" fill-opacity=".7" stroke="#9cc3d9" stroke-width="2"/>'
    o += t(22, 28, '투명 아크릴 홀더 (키트)', 13, fill='#3d6e8c')
    o += '<rect x="34" y="36" width="252" height="112" rx="6" fill="#2c6fb5"/>'
    for cx, lab in ((96, 'T'), (224, 'R')):
        o += (f'<circle cx="{cx}" cy="88" r="42" fill="#c9ccd1" stroke="#8a8f96" stroke-width="2"/>'
              f'<circle cx="{cx}" cy="88" r="30" fill="#8f949b"/>' + t(cx, 93, lab, 15, 'middle', 700, '#ffffff'))
    o += t(160, 142, 'VCC Trig Echo Gnd', 10, 'middle', 700, '#ffffff')
    for i, (name, dest) in enumerate((('VCC', '7번 c10'), ('Trig', 'D8'), ('Echo', 'D11'), ('Gnd', '뒤 띠'))):
        x = 130 + i * 20
        lx = 40 + i * 80
        o += f'<rect x="{x-3}" y="148" width="6" height="24" fill="#c9a24a"/>' + lead(x, 174, lx, 196)
        o += t(lx, 214, name, 14, 'middle', 700) + t(lx, 233, dest, 14, 'middle')
    return svg(320, 242, 'HC-SR04 초음파 센서와 아크릴 홀더: 핀 VCC, Trig, Echo, Gnd', o)


def draw_cds():
    o = shapes.cds((58, 160), (82, 160), 2.4, rise=30)
    o += t(130, 40, '머리 5.1 × 4.3 × 2.4mm', 15, weight=700) + t(130, 62, '다리 2개', 14) + t(130, 82, '방향 없음', 14)
    o += t(130, 124, '다리에 암 점퍼 끝을 끼움', 14, weight=700) + t(130, 144, '머리가 덮개 구멍을 봄', 14)
    return svg(320, 192, '조도 센서: 다리 2개, 방향 없음, 암 점퍼 두 가닥을 끼움', o)


def draw_pot():
    k, cy = 6, 112
    o = t(0, 14, '축 쪽에서 본 모습', 13, weight=700) + t(0, 30, '(핀이 아래)', 13, fill=MUTE)
    o += shapes.pot(75, cy, k) + t(75, cy - shapes.POT['case_d'] / 2 * k - 6, '지름 17', 12, 'middle', fill=MUTE)
    o += t(172, 14, '옆에서 본 모습 (mm)', 13, weight=700) + shapes.pot_side(172, cy, 4.6)
    for i, (hole, n) in enumerate(sorted(POT_PINS.items(), key=lambda kv: kv[1])):
        o += t(0, 272 + i * 20, f'핀 {n} ({POT_SIDE[n]}) → {hole}, {WIRES[hole]}번 ({LEFT[int(hole[1:])].split()[0]})', 14, weight=700 if n == 2 else 400)
    return svg(320, 312, '가변저항: 핀 3개, 왼쪽부터 1번(a14, GND), 2번(a12, A0), 3번(a10, 5V). 큰 케이스는 핀 뒤쪽에 있음', o)


def draw_lcd():
    o = '<rect x="0" y="6" width="300" height="104" rx="6" fill="#2e7d4f"/><rect x="18" y="24" width="264" height="68" rx="3" fill="#2a5bc4"/>'
    for r in range(2):
        for c in range(16):
            o += f'<rect x="{25+c*15.9}" y="{33+r*27}" width="12.5" height="21" rx="1" fill="#6d93e6" opacity=".55"/>'
    o += t(150, 130, '앞: 화면이 위를 보게 눕힘', 14, 'middle', 700)
    o += '<rect x="0" y="146" width="212" height="104" rx="6" fill="#2e7d4f"/><rect x="34" y="156" width="164" height="84" rx="4" fill="#1b1b1b"/>'
    o += '<rect x="50" y="172" width="28" height="28" rx="3" fill="#2f6fd6"/><path d="M56 186 h16 M64 178 v16" stroke="#fff" stroke-width="2.5"/>'
    o += t(64, 224, '조정 나사', 12, 'middle', 700, '#ffffff')
    for i, (name, dest) in enumerate((('GND', '12번 d14'), ('VCC', '8번 d10'), ('SDA', 'A4'), ('SCL', 'A5'))):
        y = 170 + i * 21
        o += f'<rect x="198" y="{y-3}" width="22" height="6" fill="#c9a24a"/>' + t(192, y + 5, name, 13, 'end', 700, '#ffffff')
        o += t(226, y + 5, f'→ {dest}', 14)
    o += t(106, 270, '뒤: I2C 어댑터 (핀 4개)', 14, 'middle', 700)
    return svg(320, 278, '1602 LCD 앞면과 뒷면 I2C 어댑터: 핀 GND, VCC, SDA, SCL과 파란 조정 나사', o)


def draw_sg90():
    o = '<rect x="6" y="78" width="160" height="14" rx="3" fill="#4a7fd0" opacity=".9"/>'
    o += '<rect x="28" y="56" width="116" height="80" rx="6" fill="#2f6fd6" opacity=".9"/>'
    o += '<circle cx="58" cy="52" r="14" fill="#e8e6e0" stroke="#888"/><path d="M58 44 L10 40 A6 6 0 0 0 10 54 L58 60 Z" fill="#f7f7f5" stroke="#888" stroke-width="1.5"/>'
    o += t(86, 112, 'SG90', 15, 'middle', 700, '#ffffff')
    cols = (('#e8820c', '주황 = 신호', '→ D3'), ('#d9363e', '빨강 = +', '→ 25번 h13'), ('#7a4a1e', '갈색 = GND', '→ 28번 i14'))
    for i, (c, *_) in enumerate(cols):
        y = 166 + i * 10
        o += f'<path d="M126 136 C126 {y} 150 {y} 176 {y}" fill="none" stroke="{c}" stroke-width="4"/>'
    o += '<rect x="176" y="158" width="20" height="36" rx="2" fill="#1b1b1b"/>' + t(186, 214, '3핀 플러그', 13, 'middle', fill=MUTE)
    for i, (c, name, dest) in enumerate(cols):
        y = 24 + i * 44
        o += f'<rect x="186" y="{y-11}" width="12" height="12" rx="2" fill="{c}"/>' + t(204, y, name, 14, weight=700) + t(204, y + 19, dest, 14)
    return svg(320, 222, 'SG90 서보: 주황 신호, 빨강 +, 갈색 GND, 3핀 플러그', o)


def draw_cap():
    o = shapes.cap((50, 210), (82, 182), 2.6, rise=22)
    o += t(50, 232, '+', 18, 'middle', 700) + t(82, 204, '−', 18, 'middle', 700)
    o += t(122, 44, '띠(− 표시) 쪽 = −', 15, weight=700) + t(122, 100, '지름 8 × 높이 11.5mm', 14) + t(122, 118, '50V', 14)
    o += t(122, 160, '짧은 다리(−) → j14', 15, weight=700) + t(122, 179, '(서보 GND 줄)', 14)
    o += t(122, 210, '긴 다리(+) → j13', 15, weight=700) + t(122, 229, '(서보 + 줄)', 14)
    return svg(320, 240, '100µF 전해 콘덴서: 긴 다리 +, 띠 쪽 짧은 다리 −', o)


def draw_rail():
    o = '<rect x="0" y="6" width="320" height="58" rx="6" fill="#f4f2ec" stroke="#cfcac0" stroke-width="1.5"/>'
    o += t(160, 40, '830구멍 브레드보드 (차에 안 올림)', 13, 'middle', fill=MUTE)
    o += '<path d="M150 68 V90" stroke="#5b6472" stroke-width="2" stroke-dasharray="4 3"/><path d="M144 84 L150 94 L156 84" fill="#5b6472"/>'
    o += t(162, 86, '가장자리 띠를 떼어냄', 13, fill=MUTE)
    o += '<rect x="0" y="100" width="320" height="54" rx="6" fill="#f4f2ec" stroke="#cfcac0" stroke-width="1.5"/>'
    o += '<line x1="8" y1="110" x2="312" y2="110" stroke="#2f6fd6" stroke-width="3"/><line x1="8" y1="145" x2="312" y2="145" stroke="#d9363e" stroke-width="2.5" opacity=".45"/>'
    for k in range(24):
        if k % 6 == 5:
            continue
        x = 16 + k * 12.5
        o += f'<rect x="{x-3}" y="116" width="6" height="6" rx="1.5" fill="#2b2925"/><rect x="{x-3}" y="132" width="6" height="6" rx="1.5" fill="#2b2925" opacity=".3"/>'
    o += t(0, 178, '파란 − 줄 = GND: 씀', 14, weight=700, fill='#2f6fd6') + t(0, 198, '빨간 + 줄: 안 씀', 14, fill='#b8323a')
    o += t(320, 178, '뒷면 양면테이프', 14, 'end') + t(320, 198, '약 165 × 9mm', 14, 'end', fill=MUTE)
    return svg(320, 206, '830구멍 브레드보드 가장자리에서 떼어낸 GND 레일 띠: 파란 − 줄만 씀', o)


def draw_uno():
    o = t(0, 18, 'USB 단자 = 차 뒤쪽', 14, weight=700)
    o += '<rect x="20" y="40" width="226" height="174" rx="10" fill="#1d6f8f"/>'
    o += '<rect x="4" y="62" width="44" height="40" rx="3" fill="#c3c7cc" stroke="#8a8f96"/><rect x="6" y="170" width="38" height="34" rx="3" fill="#1b1b1b"/>'
    o += lead(24, 24, 24, 60)
    o += '<rect x="32" y="46" width="208" height="162" rx="8" fill="#2b4fa0" opacity=".95"/>'
    o += '<rect x="96" y="50" width="138" height="14" fill="#1b1b1b"/><rect x="112" y="190" width="122" height="14" fill="#1b1b1b"/>'
    o += t(165, 80, '디지털 D0~D13', 12, 'middle', 700, '#ffffff') + t(173, 185, '5V GND A0~A5', 12, 'middle', 700, '#ffffff')
    o += '<rect x="62" y="88" width="176" height="87" rx="4" fill="#f4f2ec" stroke="#cfcac0"/>'
    for r in range(17):
        for c in range(10):
            o += f'<rect x="{69+r*9.8}" y="{93+c*6.8+(13.6 if c>=5 else 0)}" width="3.4" height="3.4" fill="#2b2925" opacity=".55"/>'
    o += t(252, 116, '미니', 14, weight=700) + t(252, 134, '브레드', 14, weight=700) + t(252, 152, '보드', 14, weight=700) + t(252, 170, '1~17줄', 13)
    o += t(130, 234, '위에서 본 UNO + 프로토 쉴드', 13, 'middle', fill=MUTE)
    return svg(320, 242, 'UNO 위 프로토 쉴드와 미니 브레드보드: 디지털 핀 줄, 전원·아날로그 핀 줄, USB 단자', o)


def draw_plug():
    o = t(0, 18, 'ESC 또는 조향 서보에서', 14, weight=700)
    wires = (('#f2f2ee', '흰 = 신호', 'D9 · D10', '#e8820c'), ('#d9363e', '빨강 = +', '23 · 24번', '#e8820c'),
             ('#1b1b1b', '검정 = GND', '26 · 27번', '#3b3f46'))
    for i, (c, name, dest, jc) in enumerate(wires):
        y = 56 + i * 40
        o += f'<line x1="0" y1="{y}" x2="80" y2="{y}" stroke="{c}" stroke-width="6"/><line x1="0" y1="{y}" x2="80" y2="{y}" stroke="#8a8f96" stroke-width="1" opacity=".5"/>'
        o += leg(116, y, 134, y) + f'<line x1="134" y1="{y}" x2="160" y2="{y}" stroke="{jc}" stroke-width="5" stroke-linecap="round"/>'
        o += t(168, y - 3, name, 14, weight=700) + t(168, y + 15, '→ ' + dest, 14)
    o += '<rect x="80" y="34" width="36" height="124" rx="3" fill="#1b1b1b"/>' + t(98, 178, '3핀 플러그', 13, 'middle', fill=MUTE)
    o += t(0, 204, '앞 번호 = ESC, 뒤 번호 = 조향 서보', 13, fill=MUTE)
    return svg(320, 212, 'ESC와 조향 서보의 3핀 플러그: 흰 신호, 가운데 빨강 +, 검정 GND', o)


# ---- facts derived from bb.py / rail.py --------------------------------------------------------------
def led_rows():
    """One row per LED, in wire-number order: (wire hole, name, colour, pin, resistor, rail, face hole)."""
    rows = []
    for hole in [h for h in WIRES if H[h][0] == 'led']:
        row = int(hole[1:])
        name = H[hole][1].replace(' LED 긴 다리(+)', '')
        r_from = next(a for a, b, _ in RES if b == f'f{row}')
        pin = LEFT[int(r_from[1:])].split()[0]
        side = RIGHT[row].split(':')[0]
        colour = '빨강' if '미등' in name else '노랑' if '깜빡이' in name else '흰'
        face = FACE[(side, name.split()[-1] if '깜빡이' in name else name.split()[0])]
        rows.append((hole, name, colour, pin, f'{r_from} → f{row}', f'{side} 띠', face))
    return rows


# Body face holes (docs/RC-car-body-brief.md section 5, laser guide FP and RP).
FACE = {('앞', '전조등'): '앞면 안쪽', ('앞', '깜빡이'): '앞면 바깥',
        ('뒤', '깜빡이'): '뒷면 바깥', ('뒤', '미등'): '뒷면 안쪽 (새 구멍)', ('뒤', '후진등'): '뒷면 아래 오른쪽'}


# ---- page --------------------------------------------------------------------------------------------
CSS = '''<style>
#stage1-parts .pts{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:14px;margin:14px 0}
#stage1-parts .pt{border:2px solid var(--c);border-radius:10px;padding:4px 14px 10px;background:var(--card)}
#stage1-parts .pt.wide{grid-column:1/-1}
#stage1-parts .pt h3{margin:10px 0 8px;display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
#stage1-parts .pt figure{margin:0 0 8px}#stage1-parts .pt .board{max-width:400px}
#stage1-parts .pt .figs{display:flex;flex-wrap:wrap;gap:10px}#stage1-parts .pt .figs>.board{flex:1 1 280px}
#stage1-parts dl{margin:6px 0}#stage1-parts dt{font-weight:700;color:var(--ct,var(--c));font-size:15px;margin-top:8px}
#stage1-parts dd{margin:2px 0 0;font-size:15px}
#stage1-parts .loc{display:inline-block;min-width:24px;height:24px;line-height:20px;text-align:center;border:2.5px solid var(--c);border-radius:6px;font-weight:700;font-size:13px;box-sizing:border-box;vertical-align:1px}
#stage1-parts .locs{list-style:none;padding-left:0;margin:10px 0;columns:2 340px}#stage1-parts .locs li{break-inside:avoid;margin:4px 0;font-size:15px}
#stage1-parts .locs .loc{margin-right:6px}
#stage1-parts .go{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 4px}
#stage1-parts .go a{display:inline-flex;align-items:center;min-height:44px;padding:6px 12px;border:1.5px solid var(--c);border-radius:8px;background:var(--bg);color:var(--ink);text-decoration:none;font-size:14px;font-weight:500}
#stage1-parts .go a::after{content:"↓";margin-left:6px;color:var(--mute)}
#stage1-parts .go a:hover,#stage1-parts .go a:focus-visible{outline:2px solid var(--bl);outline-offset:2px}
#stage1-parts .pt table{font-size:14px}
#pt-cap,#pt-rail{--ct:light-dark(var(--c),#c3cad4)}
#pt-led,#pt-buzz,#pt-sg90,#pt-plug{--ct:light-dark(color-mix(in srgb,var(--c) 60%,#000),var(--c))}
@media(max-width:600px){#stage1-parts .pt{padding:4px 10px 10px}}
</style>'''


def photo():
    o = ['<image href="photos/car-side.jpg" width="1600" height="1200"/>']
    for k, (col, (x, y), spot, _) in LOC.items():
        if spot:
            o.append(f'<line x1="{x}" y1="{y}" x2="{spot[0]}" y2="{spot[1]}" stroke="{col}" stroke-width="6"/>'
                     f'<circle cx="{spot[0]}" cy="{spot[1]}" r="12" fill="#ffffff" stroke="{col}" stroke-width="6"/>')
        o.append(f'<rect x="{x-50}" y="{y-50}" width="100" height="100" rx="18" fill="#ffffff" fill-opacity=".94" stroke="{col}" stroke-width="9"/>'
                 f'<text x="{x}" y="{y+23}" font-size="66" font-weight="900" text-anchor="middle" fill="#151a22">{k}</text>')
    return ('<div class="board hscroll"><figure><svg viewBox="0 0 1600 1200" role="img" aria-label="차 옆 사진에 1단계 부품 자리 A~G 표시">'
            + ''.join(o) + '</svg>\n<figcaption><span class="swipe">그림은 옆으로 밀어 봅니다. </span>위 "실제 차 사진에 표시"와 같은 사진이고, 앞이 왼쪽입니다. 덮개를 씌우기 전 사진이라 A와 B는 덮개 앞면·뒷면이 올 자리를 가리킵니다. '
            '조향 서보(원래 자리 그대로)와 와이퍼(덮개 앞유리 위)는 덮개가 없는 사진이라 표시하지 않았습니다.</figcaption></figure></div>\n'
            '<ol class="locs">' + ''.join(f'<li>{loc(k)}{v[3]}</li>' for k, v in LOC.items()) + '</ol>')


def card(cid, colour, title, tag, locs, figs, items, links, extra='', wide=False):
    head = f'<h3>{title}' + (f' <span class="tag" style="--c:{colour}">{tag}</span>' if tag else '') + (f' {loc(*locs)}' if locs else '') + '</h3>'
    fig = ''.join(f'<div class="board real"><figure>{f}</figure></div>' for f in figs)
    if len(figs) > 1:
        fig = f'<div class="figs">{fig}</div>'
    dl = '<dl>' + ''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in items) + '</dl>'
    return f'<article class="pt{" wide" if wide else ""}" id="pt-{cid}" style="--c:{colour}">{head}{fig}{dl}{extra}{go(*links)}</article>'


def cards():
    leds = led_rows()
    cross = [(a, b) for a, b, _ in RES if a[0] != b[0]]                        # resistors across the centre channel
    diag = [(a, b) for a, b in cross if a[1:] != b[1:]]
    near = [(a, b) for a, b in cross if a[1:] == b[1:] and any(a[1:] == d[0][1:] for d in diag)]   # straight ones a diagonal crosses over
    led_table = ('<table class="stack"><thead><tr><th>긴 다리(+) 선</th><th>LED</th><th>UNO 핀 · 330Ω</th><th>짧은 다리(−) · 덮개 구멍</th></tr></thead><tbody>'
                 + ''.join(f'<tr><td>{wire(h)}</td><td>{n} ({c})</td><td>{p} · {r}</td><td>{rl} · {f}</td></tr>' for h, n, c, p, r, rl, f in leds)
                 + '</tbody></table>')
    res_place = {
        '330Ω': 'LED 줄마다 1개씩, 가운데 홈을 건너 꽂음: ' + ', '.join(f'{a} → {b}' for a, b, v in RES if v == '330Ω'),
        '220Ω': '부저 줄: ' + ', '.join(f'{a} → {b}' for a, b, v in RES if v == '220Ω') + ' (가운데 홈을 건넘)',
        '10kΩ': '조도 센서 줄: ' + ', '.join(f'{a} → {b}' for a, b, v in RES if v == '10kΩ') + ' (c칸을 따라 눕혀 꽂음, 홈을 건너지 않음)',
    }
    res_table = ('<table class="stack"><thead><tr><th>값</th><th>색 띠 4개</th><th>색 띠 5개</th><th>꽂는 곳</th></tr></thead><tbody>'
                 + ''.join(f'<tr><td><b>{v}</b>{f" × {n}" if used else ""}</td><td>{" ".join(sw(b) for b in b4)}</td><td>{" ".join(sw(b) for b in b5)}</td><td>{res_place.get(v, "1단계에 안 씀")}</td></tr>'
                           for v, n, b4, b5, used in RES_ROWS)
                 + '</tbody></table>')
    return [
        card('led', 'var(--yl)', '5mm LED', '9개', 'AB', [draw_led(), draw_led_mount()], [
            ('방향', '긴 다리가 +, 짧은 다리가 −입니다. 테두리의 납작한 쪽도 − 쪽입니다. 거꾸로 꽂으면 그 LED만 안 켜집니다.'),
            ('꽂는 곳', '긴 다리(+)는 브레드보드 j1~j9에서 오는 암 점퍼 끝에 끼웁니다(14~22번). LED 다리는 점퍼 구멍보다 가늘어 헐거우므로 다리 끝을 한 번 접어 두껍게 한 뒤 끼우고 테이프로 고정합니다. '
             '짧은 다리(−)는 브레드보드로 오지 않고 앞 또는 뒤 GND 레일 띠의 파란 − 줄에 바로 꽂습니다. 후진등만 띠보다 낮아, 짧은 다리(−)에 암 점퍼 1가닥을 같은 방법(다리 끝을 접어 끼우고 테이프)으로 끼우고 그 수 끝을 뒤 띠에 꽂습니다.'),
            ('차에서 자리', '덮개 앞면과 뒷면의 구멍에 안쪽에서 밀어 넣습니다. 구멍(5.0mm)보다 큰 테두리(5.8mm)가 구멍 안쪽 면에 얹혀 빠지지 않고, 렌즈는 구멍으로 나가며, 다리는 안쪽으로 나옵니다. '
             '앞면: 안쪽 2개 전조등, 바깥 2개 깜빡이. 뒷면: 바깥 2개 깜빡이, 안쪽 2개 미등(브레이크), 아래 오른쪽 1개 후진등. '
             '뒷면의 미등 구멍 두 개(가운데에서 좌우 63.5mm)는 원래 덮개 파일에 없던 자리입니다. 아직 안 잘랐으면 파일에서 가장 바깥 구멍 두 개를 이 자리로 옮기고, 이미 잘랐으면 새로 뚫습니다(<a href="#body-asks">요청 목록</a>). 이미 자른 덮개의 가장 바깥 구멍 두 개는 바로 뒤에 옆판이 있어 램프를 못 넣으니 비워 둡니다. '
             '왼쪽·오른쪽은 운전석에서 본 방향입니다. 차 앞에서 볼 때와, 덮개 뒷면을 안쪽에서 보며 꽂을 때는 반대입니다.'),
        ], [('head', '전조등'), ('tail', '미등·브레이크'), ('turn', '깜빡이'), ('rev', '후진등')], led_table, wide=True),
        card('res', '#a88a5a', '저항', '11개', 'D', [draw_resistors()], [
            ('구별', '금색 띠(띠 4개짜리)나 조금 떨어진 끝 띠(띠 5개짜리)를 오른쪽에 두고 왼쪽부터 읽습니다. 10kΩ와 1kΩ는 둘 다 갈색·검정으로 시작합니다. '
             '띠 4개짜리는 세 번째 띠가 주황이면 10kΩ, 빨강이면 1kΩ입니다. 220Ω는 빨강·빨강, 2kΩ는 빨강·검정으로 시작합니다. 키트 저항의 띠가 4개인지 5개인지는 문서에 없어서 둘 다 적었습니다.'),
            ('방향', '저항은 방향이 없습니다. 어느 쪽으로 꽂아도 됩니다.'),
            ('차에서 자리', '모두 UNO 위 미니 브레드보드에 꽂습니다(몸통 지름 2.4mm, 길이 6.3mm). 가운데 홈은 0.3인치(7.62mm)라서 똑바로 건너는 저항은 몸통을 브레드보드에 눕혀 꽂습니다. '
             f'대각선으로 건너는 {len(diag)}개({", ".join(f"{a} → {b}" for a, b in diag)})는 같은 줄의 똑바른 저항({", ".join(f"{a} → {b}" for a, b in near)}) 위를 지나므로, 다리를 길게 둬서 몸통을 2.5mm 이상 위로 띄웁니다.'),
        ], [('head', '330Ω: 전조등'), ('buzz', '220Ω: 부저'), ('cds', '10kΩ: 조도 센서')], res_table, wide=True),
        card('buzz', 'var(--yl)', '부저 (키트)', 'A1', 'B', [draw_buzzer()], [
            ('방향', '윗면 + 표시 쪽 다리(또는 긴 다리)가 +입니다.'),
            ('꽂는 곳', f'+ 다리는 {wire("j15")} 선의 암 끝에 끼웁니다. 신호 길: UNO A1 → {wire("b15")} → 220Ω e15 → f15 → j15. − 다리는 뒤 GND 레일 띠에 바로 꽂습니다.'),
            ('차에서 자리', '차 뒤쪽, 뒤 레일 띠에서 열린 곳 오른쪽 부분입니다. 덮개 안이어도 되고 밖으로 열린 구멍은 필요 없습니다.'),
            ('고정', PROP + '− 다리를 뒤 레일 띠의 그림 자리(가운데에서 오른쪽 50mm)에 꽂고, 몸통을 그 옆 뒷면 안쪽에 양면테이프로 붙입니다. 몸통(지름 12mm)이 램프 구멍을 가리면 안 됩니다. '
             '이유: 설계가 부저를 뒤쪽 덮개 안에 두고 − 다리를 뒤 띠에 바로 꽂게 했으므로, 띠와 같은 방법으로 붙이면 다리에 힘이 가지 않습니다.'),
        ], [('buzz', '부저')]),
        card('sonar', 'var(--bl)', '뒤 초음파 HC-SR04', 'D8 · D11', 'C', [draw_sonar()], [
            ('방향', '은색 원통 두 개가 차 뒤를 똑바로, 수평으로 봅니다. Trig와 Echo가 바뀌면 거리가 안 나옵니다.'),
            ('꽂는 곳', f'핀 4개에 암 점퍼를 꽂습니다. VCC ← {wire("c10")} (10줄, 로직 5V 줄) · Trig ← UNO D8 · Echo → UNO D11 (둘 다 브레드보드를 거치지 않음) · Gnd → 뒤 GND 레일 띠.'),
            ('차에서 자리', '키트 투명 아크릴 홀더(51 × 15 × 34mm)에 끼워, 판 뒤 끝 너머로 내민 받침의 뒤 끝 가운데에 세웁니다. 홀더 뒷면은 판 뒤 끝에서 약 39mm 뒤이고, 원통 중심은 판 윗면에서 약 20mm 위입니다. '
             '덮개를 씌우면 원통이 덮개 뒷면 가운데의 큰 열린 곳(폭 84mm) 밖으로 약 6mm 나옵니다. 원통 앞 15° 안에 선이나 덮개가 없어야 합니다. '
             '무언가 가리면 약 5cm로 읽혀서 차가 뒤에 무언가 있다고 보고 후진을 막습니다. 홀더를 판 위에 두지 않는 이유: 노트북 USB 선이 플러그 바로 뒤에서 아래로 꺾여 나갈 자리가 필요합니다.'),
            ('덮개', '열린 곳은 덮개 v5에 이미 있어 따로 만들 것이 없습니다. 받침 두께만큼 홀더가 높아지므로 덮개를 약 7mm 높여 얹습니다(덮개 아래 끝이 바닥에서 약 34mm, <a href="#body-fit">덮개를 씌울 때 확인</a>). 덮개를 위에서 내려 씌우면 홀더와 원통이 뒷면 열린 곳으로 빠져나옵니다.'),
            ('받침', PROP + '덮개를 자르고 남은 3mm MDF나 아크릴 조각을 약 51 × 70mm로 자릅니다. USB 선 쪽(운전석에서 본 왼쪽) 가장자리에서 판 뒤 끝 약 5mm 뒤부터 홀더 앞까지(길이 약 19mm), 가운데 쪽으로 약 18mm를 커터칼로 잘라 내 USB 선이 내려갈 홈을 냅니다. '
             '받침 앞 끝을 UNO USB 단자 끝에서 약 4mm 뒤에, 가운데를 판 가운데에 맞춰 판 위에 붙이면 뒤 끝이 판 끝에서 약 39mm 나옵니다. 판 뒤 끝의 흰 받침대 나사 머리에 걸리면 그 자리를 파 내어 평평하게 붙입니다.'),
            ('고정', PROP + '받침은 판에, 홀더 밑면은 받침 뒤 끝 15mm에 얇은 양면테이프로 붙입니다. 폼테이프는 두꺼워 홀더가 지붕 뼈대에 가까워지므로 쓰지 않습니다. 이유: 차에 새 구멍이 필요 없고, 떼었다 다시 붙일 수 있습니다. 영구 접착은 하지 않습니다.'),
        ], [('sonar', '후방 초음파')]),
        card('cds', 'var(--bl)', '조도 센서 (CdS)', 'A2', 'D', [draw_cds()], [
            ('방향', '다리 두 개에 방향이 없습니다. 어느 다리에 어느 점퍼를 끼워도 됩니다.'),
            ('꽂는 곳', f'브레드보드에 꽂지 않고 암 끝이 있는 점퍼 2가닥으로 잇습니다. 암 끝을 조도 센서 다리에 끼우고(다리 끝을 한 번 접어 끼우고 테이프), 수 끝은 {wire("e10")} (10줄 = 5V)와 {wire("e11")} (11줄 → {wire("b11")} → UNO A2)에 꽂습니다. 10kΩ를 c11 → c14(14줄 = GND)에 c칸을 따라 눕혀 꽂습니다.'),
            ('차에서 자리', '판 위 가운데(UNO 앞쪽, 차 앞 끝에서 약 242mm)에 세운 기둥 끝입니다. 머리(빛 받는 면)가 위를 보고, 덮개 지붕의 6mm 빛 구멍 약 2mm 아래에 옵니다. 덮개를 씌워도 빛을 봐야 전조등 자동이 동작하고, 덮개가 없으면 센서가 방 안 빛을 그대로 봅니다. 기둥은 서보 플러그(ESC 플러그)와 가변저항에서 떨어져 있습니다. 켜고 끄는 기준은 회로값(5V → 조도 센서 → A2 → 10kΩ → GND)으로 코드에 정해 두어 맞출 것이 없습니다: 센서를 손으로 가리면 켜지고, 교실 밝기에서는 꺼집니다. 센서가 구멍을 보지 않으면 늘 어둡게 읽혀 자동 모드에서 전조등이 계속 켜집니다.'),
            ('기둥', PROP + '얇은 종이를 접은 삼각 기둥(한 변 약 8mm, 높이 약 73mm)을 판에 양면 폼테이프로 붙이고, 센서 머리를 기둥 끝에 테이프로 붙입니다. 33·34번 점퍼는 기둥을 따라 올립니다. 높이는 덮개를 씌운 뒤 구멍 약 2mm 아래에 맞춥니다(LCD 받침과 같은 규칙). 이유: 덮개를 벗길 때 뽑을 것이 없고, 센서가 구멍 바로 밑에서 어긋나지 않습니다.'),
            ('덮개', '지붕의 6mm 빛 구멍은 덮개 v5에 이미 있습니다. 구멍 둘레 덮개의 어느 부분도 바닥에서 163.6mm보다 낮지 않아, 기둥 끝(약 162mm)이 덮개에 닿지 않습니다.'),
        ], [('cds', '조도 센서')]),
        card('pot', 'var(--bl)', '가변저항', 'A0', 'D', [draw_pot()], [
            ('방향', '핀 번호는 축 쪽에서 보고 핀이 아래로 가게 놓았을 때 왼쪽부터 1, 2, 3번입니다. 가운데 2번이 A0로 가는 선입니다. 1번과 3번이 바뀌면 돌리는 방향만 반대가 됩니다(시계 방향으로 돌릴 때 A0 값이 커지는 쪽이 맞는 연결).'),
            ('꽂는 곳', f'브레드보드에 꽂지 않고 수-암 점퍼 3가닥(30~32번)으로 잇습니다. 수 끝: {wire("a10")} (10줄 = 5V) → 핀 3, {wire("a12")} → 핀 2 (12줄을 거쳐 {wire("b12")}로 UNO A0), {wire("a14")} (14줄 = GND) → 핀 1. 암 끝은 가변저항 핀에 끼웁니다. 핀이 폭 1mm의 납작한 쪽이라 암 끝이 헐거우므로 끝까지 힘주어 밀어 넣습니다.'),
            ('차에서 자리', '판 위 UNO 앞, (운전석에서 본) 왼쪽 가장자리 쪽입니다(몸통 가운데가 UNO 앞 끝에서 약 22mm 앞). 오른쪽 가장자리에는 서보 플러그가 놓입니다. 축이 위, 핀이 차 앞쪽을 향하게 눕힙니다. 케이스(지름 17mm, 깊이 9.2mm)가 브레드보드에 서면 10~14줄의 점퍼에 닿으므로 브레드보드에 세우지 않습니다. 덮개를 씌우면 손이 닿지 않습니다(<a href="#finish">다는 순서</a>에서 씌우기 전에 100%로 돌려 둠).'),
            ('고정', PROP + '케이스 뒷면(평평한 쪽)을 양면 폼테이프로 판에 붙입니다. 이유: 판에 구멍을 내지 않고, 떼었다 다시 붙일 수 있습니다.'),
        ], [('pot', '가변저항')]),
        card('lcd', 'var(--gn)', '1602 LCD + I2C 어댑터', 'A4 · A5', 'E', [draw_lcd()], [
            ('방향', '화면이 위를 보게 눕힙니다. 위에서 읽습니다.'),
            ('꽂는 곳', f'뒷면 어댑터의 핀 4개에 암 점퍼를 꽂습니다. VCC ← {wire("d10")} · GND → {wire("d14")} · SDA → UNO A4 · SCL → UNO A5 (둘 다 브레드보드를 거치지 않음). LCD 선은 30cm 이하로 합니다.'),
            ('차에서 자리', '판 위, 조도 센서 기둥과 가변저항보다 앞(덮개 창 바로 아래, 차 앞 끝에서 약 117~197mm)에 화면 위로 눕혀 받침 위에 둡니다. 긴 변이 앞뒤로 가고, 앞뒤 가로 뼈대 두 개 사이에 2~5mm 여유로 들어갑니다. 핀 쪽(뒤)은 뒤 가로 뼈대 밑으로 지나갑니다. 덮개를 벗기면 핀 4개와 파란 조정 나사에 손이 닿아야 합니다.'),
            ('덮개', '앞유리의 창(74 × 30mm)은 덮개 v5에 이미 있고, 2mm 아크릴 창 덮개가 바깥에서 덮습니다. LCD 유리면은 바닥에서 약 146mm에 두며 창 안쪽면(LCD 앞 끝 위에서 약 147mm)보다 약 1mm 아래입니다.'),
            ('받침', PROP + '높이 약 40mm 받침(윗면 바닥에서 약 126mm, LCD 모듈 두께 약 20mm)을 판 위에 두고, LCD는 받침에, 받침은 판에 양면 폼테이프로 붙입니다. '
             '이유: 덮개가 설계 높이로 얹히면 창 안쪽면이 약 147mm라 유리면이 바로 밑에 오고, 정확한 높이는 덮개를 씌운 뒤 정해야 하므로 폼테이프로 다시 붙일 수 있게 합니다.'),
        ], [('lcd', 'LCD')]),
        card('sg90', 'var(--or)', '와이퍼 서보 SG90', 'D3', '', [draw_sg90()], [
            ('방향', '선 색으로 봅니다: 주황 = 신호, 빨강 = +, 갈색 = GND. ESC나 조향 서보와 선 색이 다릅니다.'),
            ('꽂는 곳', f'주황 → 주황 점퍼 → UNO D3. 빨강 → {wire("h13")} (서보 + 줄, ESC의 5.6V). 갈색 → {wire("i14")} (서보 GND 줄).'),
            ('차에서 자리', '덮개 앞유리 오른쪽, 덮개 바깥입니다. 팔이 LCD 창 덮개 위를 쓸어 갑니다. 보여야 의미가 있는 부품입니다. 덮개 안쪽 창 아래에는 들어갈 자리가 없습니다(옆 뼈대와 가로 뼈대 사이가 3~4mm뿐). 선 길이는 약 25cm이고, 선 홈으로 들어가 판 위 플러그까지 갑니다. 모자라면 점퍼로 늘리고 이음을 테이프로 감습니다.'),
            ('덮개', '선 홈(10 × 5mm)은 앞유리 오른쪽 판(K5R)의 선택(파랑) 층입니다. 1단계는 와이퍼를 쓰므로 K5R을 자를 때 파랑 층을 켭니다. 켜지 않고 잘랐으면 그 자리에 10 × 5mm 홈을 커터칼로 냅니다(<a href="#body-asks">요청 목록</a>).'),
            ('고정', PROP + 'SG90 몸통을 홈 옆 바깥 면에 양면 폼테이프로 붙이고, 선은 홈으로 넣어 UNO까지 보냅니다. 덮개 겉면이 굽어 있어 서보 밑면 아래 높이가 4~6mm 차이 나므로, 폼테이프를 겹치거나 쐐기를 대어 서보가 기울지 않게 붙입니다. 덮개 없이 달릴 때는 판 위 LCD 받침 옆에 약 32~37mm 받침을 세워 그 위에 붙이고, 팔이 LCD 유리 바로 위를 쓸도록 받침 높이를 맞춥니다(판 위에 바로 붙이면 팔이 유리보다 약 31mm 낮음). 이유: 떼어 낼 수 있고, 덮개에 나사 구멍을 더 내지 않아도 됩니다.'),
        ], [('wiper', '와이퍼')]),
        card('cap', '#3b3f46', '100µF 콘덴서', '키트', 'D', [draw_cap()], [
            ('방향', '긴 다리가 +입니다. 옆면 띠(− 표시)가 있는 쪽 다리가 −입니다. 전해 콘덴서는 거꾸로 꽂지 않습니다.'),
            ('꽂는 곳', '브레드보드에 직접: 긴 다리(+) j13(13줄 f~j, 서보 + 줄), 짧은 다리(−) j14(14줄 f~j, 서보 GND 줄). 서보 전원의 흔들림을 받아 줍니다.'),
            ('차에서 자리', '미니 브레드보드 위. 몸통(지름 8mm, 높이 11.5mm)은 곧게 세우지 않고 다리를 왼쪽(줄 번호가 작은 쪽)으로 약 5mm 구부려 구멍 왼쪽에 세웁니다. '
             '몸통 가운데가 약 11.6줄, j줄에서 약 1mm 바깥(UNO 전원·아날로그 핀 줄 쪽)이라 몸통의 절반이 브레드보드 아래 가장자리 밖으로 나옵니다. '
             '이 자리가 주변 점퍼 머리에서 0.5mm 이상 떨어집니다. j13·j14에 곧게 세우거나 눕히면 점퍼에 닿습니다. 긴 다리(+)가 왼쪽, 띠 쪽 짧은 다리(−)가 오른쪽입니다.'),
        ], [('esc', 'ESC·서보 전원 (100µF 포함)')]),
        card('rail', '#5b6472', 'GND 레일 띠', '앞 1 · 뒤 1', 'AB', [draw_rail()], [
            ('모양', '키트 830구멍 브레드보드 위아래 가장자리의 +/− 줄을 떼어낸 것입니다. 파란 − 줄 하나만 씁니다. − 줄이 가운데서 끊긴 띠(빨강·파랑 선이 가운데서 끊겨 있음)는 끊긴 곳을 짧은 수-수 점퍼로 잇습니다. 띠는 자르지 않고 통째로(약 165 × 9mm) 씁니다. 830구멍 브레드보드 하나에서 나오는 띠 두 개를 앞에 하나, 뒤에 하나 붙입니다.'),
            ('꽂는 것', f'앞 띠: 앞 LED 4개의 −, UNO GND(두 번째)로 가는 수-수 선 1가닥. 순서: {rail_order(FRONT)}. '
             f'뒤 띠: 뒤 LED 4개의 −, 후진등 − 다리에 끼운 암 점퍼 1가닥, 초음파 Gnd, 부저 −, UNO GND(세 번째)로 가는 수-수 선 1가닥. 순서: {rail_order(REAR)}. '
             '순서는 덮개 구멍 순서와 같습니다(<a href="#rails-h">레일 띠 그림</a>).'),
            ('앞 띠 자리', '덮개 앞면 안쪽, 앞 LED 구멍 바로 아래(바닥에서 73~82mm)에 띠 뒷면 양면테이프로 가로로, 가운데에 맞춰 붙입니다. 이 높이에서 앞면 판의 폭은 약 158mm라, 띠(약 165mm)의 양 끝(구멍이 없는 부분)이 판 밖으로 약 4mm씩 나옵니다. 가운데에서는 2단계 초음파 구멍의 위쪽 약 4mm와 카메라 구멍의 아래쪽 약 2mm를 안에서 가립니다. 1단계에는 비어 있는 구멍입니다. 2단계에서 앞 초음파·카메라를 달면 띠를 초음파 구멍 아래(바닥에서 51~60mm)로 내려 붙이고, 앞 LED 4개의 짧은 다리(−)는 거기까지 닿지 않으므로 각각 암-암에 수-수를 꽂은 점퍼 한 줄로 띠에 잇습니다(암-암 4, 수-수 4 더). 2단계에서 새로 드는 암 끝은 이 4가닥을 합해 16가닥(HC-06 4, 앞 초음파 4, 바퀴 속도 TCRT5000 3, 카메라 업로드 때 IO0–GND 1)이라 키트에 남는 암-암(1단계 뒤 3~8가닥)으로는 모자라므로, 2단계 주문에 든 암-암 40가닥과 수-암 40가닥(각 20cm)으로 채웁니다. 브레드보드 쪽 배선, 선 번호, 코드는 그대로입니다. LED 위쪽에는 보닛 뼈대(R1)가 앞면에서 6.6mm 뒤에 있어 띠(두께 8.5mm)가 들어가지 않습니다. 짧은 다리(−)는 그 LED 바로 아래, 그림의 번호 구멍에 꽂습니다. ' + STRIP_HOLES),
            ('뒤 띠 자리', REAR_RULE),
        ], [('gnd', 'GND')]),
        card('uno', 'var(--gn)', 'UNO + 프로토 쉴드 + 미니 브레드보드', '', 'DG', [draw_uno()], [
            ('모양', '프로토 쉴드가 UNO 위에 꽂히고, 그 위에 미니 브레드보드(170구멍)가 붙어 있습니다. 줄 번호 1~17, 칸 a~e와 f~j. 같은 줄의 a~e끼리, f~j끼리 이어지고 가운데 홈을 건너서는 이어지지 않습니다. UNO 핀은 쉴드 위 소켓에 그대로 나와 있습니다.'),
            ('꽂는 곳', 'UNO 소켓에 19가닥. 브레드보드로 가는 선 1~6, 9~11, 13번. UNO 핀에 바로: D3 와이퍼, D8 Trig, D9 ESC, D10 조향 서보, D11 Echo, A4 SDA, A5 SCL, GND(두 번째) 앞 띠, GND(세 번째) 뒤 띠. '
             '비워 두는 소켓: D0, D1, D2, D12, A3, 3.3V, VIN.'),
            ('차에서 자리', '판 뒤쪽 황동 기둥 위에 이미 고정되어 있습니다(판 위로 약 40~50mm). 덮개 안쪽이 점퍼 끝을 누르면 안 됩니다. USB 단자는 차 뒤쪽입니다. '
             '830구멍 큰 브레드보드 본체는 차에 올리지 않습니다.'),
        ], [('all', '전체 (19가닥)'), ('usb', '노트북 USB'), ('v5', '로직 5V 줄'), ('gnd', 'GND')]),
        card('plug', 'var(--or)', 'ESC와 조향 서보 (차에 달린 것)', 'D9 · D10', 'F', [draw_plug()], [
            ('방향', '3핀 플러그의 가운데 자리가 +(빨강)입니다. 흰 선 자리에 꽂은 점퍼가 UNO로 갑니다.'),
            ('꽂는 곳', f'ESC: 흰 → 주황 점퍼 → UNO D9, 빨강 → {wire("f13")}, 검정 → {wire("g14")}. ESC 빨강이 5.6V를 내보내 13줄 f~j가 서보 + 줄이 됩니다. '
             f'조향 서보: 흰 → UNO D10, 빨강 → {wire("g13")}, 검정 → {wire("h14")}. 서보 + 줄(13줄 f~j)과 로직 5V 줄(10줄 a~e)은 절대 잇지 않습니다.'),
            ('차에서 자리', 'ESC는 판 아래, 조향 서보는 원래 자리 그대로 둡니다. 차 섀시에 새 구멍을 내지 않습니다. 선이 UNO까지 당기지 않고 닿아야 하고, 모자라면 점퍼로 늘리고 이음을 테이프로 감습니다. ESC 방열판 위는 10mm 이상 비워 둡니다.'),
        ], [('esc', 'ESC'), ('steer', '조향 서보')]),
    ]


BUNDLES = [
    PROP + '앞 묶음(14~17번과 앞 띠 GND 선, 5가닥)은 UNO에서 판 윗면 한쪽 가장자리(LCD 받침 옆)를 따라 앞으로 보내고, 판에 테이프로 몇 군데 붙인 뒤 판 앞 끝에서 앞 띠로 내립니다. '
    '이유: 판 아래는 ESC와 모터 선이 있어 신호선을 떨어뜨려야 하고, 판 위가 가장 짧고 바퀴에서 멉니다.',
    '덮개 앞면은 차 앞 끝보다 약 22mm 앞에 있어 브레드보드에서 앞 램프까지 약 40cm입니다. 앞으로 가는 5가닥(앞 LED 4개의 + 선, 앞 띠 GND 선)은 길이가 모자라면 한 번만 더 잇습니다: 선 끝의 수 끝에 암-암 하나를 꽂고, 그 반대쪽 암 끝에 수-수 하나를 꽂아 늘린 뒤 이음을 테이프로 감습니다(이음마다 암-암 1, 수-수 1 더). 5가닥을 모두 이어도 암 끝은 29개입니다. 덮개 없이 달릴 때는 램프가 더 가까워 점퍼 하나로 닿으면 잇지 않습니다.',
    PROP + '뒤 묶음(18~22번, 29번, 뒤 띠 GND 선, 초음파 4가닥)은 UNO 뒤에서 USB 플러그 위를 지나, 판 뒤 끝 바로 뒤에서 양옆으로 갈라져 뒤 띠로 내려갑니다. 초음파 4가닥은 홀더 앞에서 핀으로 올라갑니다. 받침 옆 가장자리에 테이프로 한 번 붙이고, USB 선이 내려가는 홈은 비워 둡니다. 이유: 가장 짧은 길이고 바퀴와 모터 쪽을 지나지 않습니다.',
    PROP + '덮개를 벗길 때 LED·부저 이음을 빼지 않고, 덮개를 차 옆에 내려놓을 만큼 선에 여유를 둡니다. 이유: LED 다리 이음은 매번 빼면 헐거워집니다.',
    'ESC와 서보 선이 신호선과 만나면 나란히 두지 않고 직각으로 건넙니다. 바퀴, 조향 링크, 모터 근처에 늘어진 선이 없어야 합니다.',
]

ORDER = [
    '판 위, 덮개 없이: 미니 브레드보드에 저항 11개(LED마다 하나씩 따로), 브레드보드 위 점퍼 2개(b3 → a6, e14 → f14), 100µF(긴 다리 + j13, 띠 쪽 짧은 다리 − j14, 다리를 왼쪽(줄 번호가 작은 쪽)으로 구부려 몸통을 구멍 왼쪽에 세움)를 꽂습니다.',
    'UNO에서 브레드보드로 가는 선 1~6, 9~11, 13번을 꽂습니다.',
    '가변저항을 판 위 UNO 앞 왼쪽에 등을 대고 눕혀 붙입니다(양면 폼테이프, 제안). 30~32번 점퍼의 수 끝을 a10·a12·a14에, 암 끝을 가변저항 핀 3·2·1에 끼웁니다(핀이 납작하므로 끝까지 힘주어).',
    'ESC 플러그(23·26번, D9)와 조향 서보 플러그(24·27번, D10)를 꽂습니다. 둘 다 원래 자리 그대로입니다.',
    '받침을 <a href="#pt-sonar">뒤 초음파 카드</a>대로 잘라 판 위에 붙이고, 뒤 초음파를 홀더째 받침 뒤 끝 가운데에 뒤를 똑바로 보게 세워 붙입니다(얇은 양면테이프, 제안). '
    '노트북 USB 선(키트에 든 선)을 UNO에 꽂고, 플러그 끝 보호대 바로 뒤(판 뒤 끝)에서 아래로 둥글게 꺾어 받침의 홈으로 내립니다. 접지 말고 반지름 약 18mm로 둥글게 꺾습니다. 덮개를 씌우면 이 선이 뒤 띠 바로 앞에서 띠 아래로 지나 열린 곳 아래쪽으로 나갑니다. '
    'VCC(7번), Trig(D8), Echo(D11)를 꽂고, Gnd는 뒤 레일 띠를 붙인 뒤 꽂습니다.',
    'LCD를 창 아래 자리(차 앞 끝에서 약 117~197mm)의 받침(약 40mm, 제안) 위에 눕혀 붙이고 VCC(8번), GND(12번), SDA(A4), SCL(A5)을 꽂습니다.',
    '와이퍼 SG90을 덮개 앞유리 오른쪽 바깥 면의 선 홈 옆에 붙이고(양면 폼테이프, 제안), 선을 홈으로 넣어 주황 → D3, 빨강 → 25번(h13), 갈색 → 28번(i14)에 꽂습니다. 덮개는 아직 차 옆에 둡니다.',
    '덮개 앞면 안쪽: 앞 레일 띠를 통째로 LED 구멍 바로 아래에 띠 뒷면 양면테이프로 가로로 붙이고, LED를 구멍에 안쪽에서 끼운 뒤 짧은 다리(−)를 띠에 꽂습니다.',
    '조도 센서를 종이 삼각 기둥(높이 약 73mm, 제안) 끝에 붙이고, 기둥을 판 위 가운데(차 앞 끝에서 약 242mm)에 붙입니다. 33·34번 점퍼의 수 끝을 e10·e11에, 암 끝을 센서 다리에 끼우고(다리 끝을 접어 끼우고 테이프) 기둥을 따라 올립니다. 점퍼 머리 두 개를 나란히 기둥 안에 넣으면 기둥(한 변 약 8mm)에 꼭 끼므로, 다리를 기둥 밖으로 꺾어 점퍼 머리는 기둥 옆에 둡니다. 덮개를 씌운 뒤 센서 머리가 빛 구멍 약 2mm 아래에 오도록 높이를 맞춥니다.',
    '덮개 뒷면 안쪽: 뒤 레일 띠를 통째로 가운데 열린 곳 앞을 가로질러 붙입니다(양 끝만 테이프). 뒤 LED를 끼우고 짧은 다리(−)를 띠에 꽂습니다. 후진등은 띠보다 낮아 짧은 다리(−)에 암 점퍼를 끼우고 그 수 끝을 띠에 꽂습니다. 자세한 규칙은 <a href="#pt-rail">GND 레일 띠 카드</a>의 "뒤 띠 자리". 부저(− 다리를 뒤 띠의 열린 곳 오른쪽에, 몸통은 양면테이프, 제안)와 초음파 Gnd도 뒤 띠에 꽂습니다.',
    'LED 긴 다리(+)에 14~22번 암 점퍼 끝을, 부저 +에 29번을 끼웁니다(<a href="#pt-led">5mm LED 카드</a>대로 다리 끝을 접어 끼우고 테이프). 앞 띠 GND 선은 UNO GND(두 번째), 뒤 띠 GND 선은 GND(세 번째)에 꽂습니다. 선은 위 "선 묶음"대로 보냅니다.',
    '가변저항을 가운데쯤 돌려 노트북 주행 화면 계기판 아래가 "최대 출력 50%"가 되게 맞춥니다(가변저항이 전체 출력의 0~100%를 정하고, 끝까지 올리면 3단에서 전체 출력이 나갑니다. 주행해 보기 전에는 50%로 둡니다). <a href="#stage1-check">1단계 점검</a>에서 1단, 액셀 끝까지일 때 핸들 입력 화면의 "출력"이 25인지 확인한 뒤 덮개를 씌웁니다. 덮개를 씌우면 손이 닿지 않습니다.',
    '덮개를 씌웁니다. 뒤 초음파 핀의 네 선은 점퍼 머리 바로 위에서 앞쪽으로 꺾어 둔 뒤 씌웁니다. 덮개가 선을 당기면 안 됩니다. 노트북 USB 선은 뒤 띠 바로 앞에서 띠 아래로 지나 뒷면 열린 곳 아래쪽으로 나오게 하고, 뒤 초음파 홀더와 원통은 열린 곳으로 빠져나오게 내려 씌웁니다. 덮개는 차에 있는 덮개 기둥에 클립으로 거는 방법(기둥이 올라오는 자리의 MDF 덮개판에 구멍을 뚫음)과 양면테이프·벨크로 패드를 함께 써서 고정하고, 자리는 차에서 정합니다. 덮개 아래 끝이 바닥에서 약 34mm, 아치 가운데가 바퀴 축보다 약 7mm 위여야 합니다. 이보다 낮으면 뒤 초음파 홀더가 지붕 뼈대에 닿습니다.',
    '덮개를 씌운 채 확인(<a href="#code">1단계 코드</a>를 올리고 노트북 프로그램을 연결한 뒤): 시동 → R단에서 계기판 뒤 거리가 "-" 또는 100cm 이상인지(가까운 값이 나오면 선이나 덮개가 원통 앞을 가리는 것이므로 원통 앞을 비웁니다), '
    'LCD가 창 바로 밑에 보이는지(아니면 받침 높이를 고쳐 다시 붙임), 전조등 자동(버튼 3 두 번)에서 조도 센서 구멍을 손으로 가리면 전조등이 켜지는지(센서 기둥 높이를 맞춘 뒤).',
    '덮개를 씌운 상태와 벗긴 상태에서 각각 한 번씩 1단계 점검(<a href="#stage1-check">1단계 점검</a>)을 합니다. 조도 센서가 6mm 구멍으로 보아 덮개가 없을 때보다 빛을 덜 받기 때문입니다.',
    '켜는 순서: 바퀴 띄우기 → USB 연결 → 배터리 연결 → ESC 스위치. 끌 때는 ESC 스위치 → 배터리 분리.',
]

STRIP_HOLES = ('구멍은 줄마다 50개(5개씩 10묶음)이고 띠 양 끝 약 9mm에는 없습니다. 구멍 번호는 운전석에서 본 왼쪽 끝 구멍을 1번으로 센 − 줄 순서입니다(그림의 파란 숫자). 뒤 띠는 덮개 뒷면을 안쪽에서 보며 꽂으므로 1번이 오른쪽 끝입니다. '
               'LED 다리 간격이 구멍 간격과 맞지 않으므로 짧은 다리는 그 번호 구멍까지 1~2mm 구부려 꽂습니다.')
# Rear strip: whole, across the opening and below the transducers (about H 98-114), which it must never be in front of.
REAR_RULE = ('덮개 뒷면 안쪽, 바닥에서 69~78mm 높이에 띠를 통째로 가로로, 가운데에 맞춰 붙입니다. 가운데 열린 곳(폭 84mm) 앞은 띠가 건너가고, 열린 곳 양옆의 약 40mm씩만 양면테이프로 붙습니다. '
             '띠는 뒤 초음파 원통(바닥에서 약 98~114mm)보다 아래라 초음파를 가리지 않습니다. 노트북 USB 선이 띠 바로 앞에서 띠 아래로 지나갑니다. '
             f'후진등은 다른 램프보다 31mm 낮아 짧은 다리(−)가 띠에 닿지 않으므로, − 다리에 암 점퍼를 끼우고 그 수 끝을 후진등 바로 위 {next(n for it, _, n in rail_assign(REAR) if it[3] == "jumper")}번 구멍에 꽂습니다. '
             '구멍 쓰임: 열린 곳 왼쪽에 깜빡이·미등의 −, UNO GND 선, 초음파 Gnd / 오른쪽에 깜빡이·미등의 −, 부저 −, 후진등 − 점퍼. ' + STRIP_HOLES + ' 부저는 램프 구멍을 가리지 않게 붙입니다.')

BODY_ASKS = [
    '덮개는 v5(3mm 아크릴 틀, 휘는 3mm MDF 판 K1~K9, 2mm 아크릴 LCD 창 덮개)로 정해졌습니다. 아래는 그 덮개에 더 필요한 것입니다.',
    '아직 안 잘랐다면: RP.svg에서 뒷면의 가장 바깥 구멍 두 개를 가운데에서 좌우 63.5mm로, 같은 높이에서 옮깁니다. 앞유리 오른쪽 판 K5R은 선택(파랑) 층을 켜서 자릅니다(와이퍼 선 홈 10 × 5mm).',
    '이미 잘랐다면: 뒷면의 같은 자리(가운데에서 좌우 63.5mm, 깜빡이 구멍과 같은 높이)에 5mm 구멍 두 개를 뚫습니다. 아크릴 3mm라 작은 드릴 날로 먼저, 천천히 하거나 뜨거운 못으로 녹입니다. K5R에는 10 × 5mm 홈을 커터칼로 냅니다.',
    '덮개를 차에 고정하는 방법: 차에 있는 덮개 기둥에 클립으로 거는 방법(기둥이 올라오는 자리의 MDF 덮개판에 구멍을 뚫음)과 양면테이프·벨크로 패드를 함께 씁니다. 자리는 차에서 정합니다. 덮개 아래 끝이 바닥에서 약 34mm, 아치 가운데가 바퀴 축보다 약 7mm 위가 되게 고정합니다. 뒤 초음파 홀더가 받침 위에 서 있어 이만큼 높여야 지붕 뼈대에 닿지 않습니다.',
]

BODY_FIT = [
    '뒤 초음파 홀더(51 × 15 × 34mm, 받침 위 높이 89~123mm): 윗면이 지붕 세로 뼈대 SL2·SR2(가장 낮은 곳 125.2mm)와 약 2.2mm 떨어집니다. 덮개를 설계보다 낮게 얹으면 닿습니다. 원통은 뒷면 열린 곳 밖으로 약 6mm 나오고, 열린 곳이 아래 끝까지 트여 있어 덮개를 위에서 내려 씌울 때 걸리지 않습니다.',
    '뒤 초음파 핀의 점퍼 머리 윗면과 지붕 판 K9 사이가 약 6.7mm입니다. 덮개를 씌우기 전에 네 선을 머리 바로 위에서 앞쪽으로 꺾어 둡니다.',
    '앞바퀴를 30°까지 꺾어도 아치에 닿지 않는다는 계산은 조향 축이 바퀴 한가운데에 있다고 어림한 값이고, 25°에서 여유가 약 3.3mm입니다. 조향 축이 바퀴 가운데보다 약 10mm 안쪽이면 25° 근처에서 닿을 수 있으므로, 덮개를 씌우고 핸들을 양쪽 끝까지 돌려 닿지 않는지 봅니다.',
    '앞 왼쪽 전조등의 + 다리에 끼운 점퍼 머리 윗면과 보닛 뼈대 R1 아래 가장자리 사이가 약 0.3mm입니다. 덮개를 씌울 때 걸리면 다리를 아래로 조금 굽혀 점퍼 머리를 내립니다.',
    '뒤 초음파 원통은 뒷면 열린 곳 밖으로 나와 덮개가 빔을 가리지 않습니다. USB 선은 받침 홈으로 내려가 홀더 앞면과 약 1mm, 뒤 띠 앞면과 약 0.2mm 떨어져 지나고, 띠 아래로 열린 곳을 빠져나갑니다.',
    '덮개는 차보다 깁니다: 앞면은 차 앞 끝(G 0)보다 약 22mm 앞, 뒷면은 차 뒤 끝(G 370)보다 약 30mm 뒤, 위 뼈대는 G 417까지 갑니다. 그래서 앞 램프 선이 길어집니다.',
]

NO_BODY = [
    '레일 띠와 LED는 차에 직접 붙입니다: 앞 띠는 앞 범퍼 앞면에 가로로 붙이고 LED는 앞을 보게 구부립니다. 뒤 띠는 뒤 초음파 홀더 윗면이나 뒤 범퍼에 가로로 붙이고 LED는 뒤를 보게 하되, 초음파 원통 앞에는 두지 않습니다. 띠(약 165mm)가 범퍼보다 길면 가운데만 붙이고, 앞바퀴를 끝까지 꺾어 띠 끝에 닿지 않는지 봅니다.',
    '와이퍼 SG90은 판 위 LCD 받침 옆에 약 32~37mm 받침을 세워 그 위에 붙이고, 팔이 LCD 유리 바로 위를 쓸도록 받침 높이를 맞춥니다.',
    '조도 센서 기둥, LCD 받침, 뒤 초음파, 모든 배선과 코드는 덮개가 있을 때와 똑같습니다. 센서는 방 안 빛을 그대로 봅니다.',
    '앞 램프 선은 더 짧아져 점퍼 하나로 닿으면 잇지 않습니다.',
]


def section():
    return '\n'.join([
        '<section class="band" id="stage1-parts">', CSS,
        '<div class="hd"><h2>1단계 부품과 차에 달기</h2><p>1단계 부품마다 모양, 꽂는 방향, 꽂는 자리, 다 만든 차에서 놓이는 자리를 모았습니다. 선 번호(1~34)와 구멍 이름은 위 1단계 그림과 같습니다.</p></div>',
        '<p>부품 그림은 흔한 모양으로 그렸습니다. 키트 부품은 색이나 크기가 조금 다를 수 있으니 다리 길이, + 표시, 핀 이름을 봅니다. 부품마다 있는 단추를 누르면 아래 "1단계 점검"으로 가서 그 부품의 회로만 진하게 보입니다. 키트에 든 부품 목록은 <a href="#env">환경 정보</a>에 있습니다.</p>',
        '<h3>다 만든 차에서 자리</h3>', photo(),
        '<h3>부품별 모양, 방향, 자리</h3>', '<div class="pts">', *cards(), '</div>',
        '<h3>선 묶음</h3>', '<ul>' + ''.join(f'<li>{x}</li>' for x in BUNDLES) + '</ul>',
        '<h3 id="finish">1단계 마무리: 다는 순서</h3>', '<ol>' + ''.join(f'<li>{x}</li>' for x in ORDER) + '</ol>',
        '<div class="note" id="no-body"><b>덮개 없이 달릴 때</b> 덮개가 끝나지 않아도 1단계는 달려야 합니다.<ul>' + ''.join(f'<li>{x}</li>' for x in NO_BODY) + '</ul></div>',
        '<div class="note" id="body-fit"><b>덮개를 씌울 때 확인</b><ul>' + ''.join(f'<li>{x}</li>' for x in BODY_FIT) + '</ul></div>',
        '<div class="note" id="body-asks"><b>덮개 담당 동료에게 요청한 것</b> (덮개 설명서 <code>docs/RC-car-body-brief.md</code>의 "Cover v5 check"). 부품은 위 자리에 두고, 덮개 쪽 자리는 덮개 v5에 맞춥니다.<ul>'
        + ''.join(f'<li>{x}</li>' for x in BODY_ASKS) + '</ul>'
        + PROP + '표시는 문서에 정해진 값이 없어 이 페이지가 정한 자리와 고정 방법입니다. 이유를 함께 적었습니다.</div>',
        '</section>', ''])


SNIPPET = '''// Stage 1 parts section: each part's link selects its function in the check section; the link's href scrolls there.
document.getElementById('stage1-parts').addEventListener('click',e=>{const a=e.target.closest('a[data-pick]');if(a)pick(a.dataset.pick)});
'''

if __name__ == '__main__':
    open(sys.argv[1], 'w', encoding='utf-8').write(section())
    open(sys.argv[2], 'w', encoding='utf-8').write(SNIPPET)
