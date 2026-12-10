# Realistic rendering of the mini breadboard (170 holes, on the proto shield) with the stage 1 plan from bb.py,
# the numbered list of wires that leave it, the same breadboard on the proto shield with the UNO sockets,
# and the shield view's colour key. Writes the four, joined by '\n@@SPLIT@@\n', to argv[1].
import math
import re
import sys

import shapes
import bb2
from bb import BADGE, COLS, H, LINKS, RES, SOCKET_TAG, TAG, WIRES
F = lambda key: f' data-f="{TAG[key]}"'

LEG = []
WIRE = {'sig': '#e0b000', 'led': '#1f9d55', 'gnd': '#3b3f46', 'v5': '#d9363e', 'srv': '#e8820c', 'sen': '#2f6fd6', 'pu': '#7d4cc2'}

# Breadboard grid in px: hole pitch (0.1 in), column 1, row a, top margin. The 3D view reads these too.
PITCH, X0, YTOP, PAD = 34, 90, 70, 10
MM = PITCH / 2.54                    # px per mm
BOARD_MM = (47, 35)                  # mini breadboard outline [m]
CHANNEL = 3                          # pitches from row e to row f: the centre channel is 0.3 in, rows within a half 0.1 in
YS = {c: YTOP + i * PITCH + ((CHANNEL - 1) * PITCH if i >= 5 else 0) for i, c in enumerate(COLS)}
MARGIN_MM = ((BOARD_MM[0] - 16 * 2.54) / 2, (BOARD_MM[1] - (CHANNEL + 8) * 2.54) / 2)   # board edge to the hole grid, x and y
# The 100 uF stands with both legs bent sideways so that it clears the jumpers: its centre at this (fractional)
# column and this many mm past row j, toward the power header, half over the board's lower edge.
CAP_AT = (11.6, 1)
BANDS = {'220Ω': ('#d9363e', '#d9363e', '#7a4a1e'), '330Ω': ('#e8820c', '#e8820c', '#7a4a1e'), '10kΩ': ('#7a4a1e', '#151515', '#e8820c'),
         '1kΩ': ('#7a4a1e', '#151515', '#d9363e'), '2kΩ': ('#d9363e', '#151515', '#d9363e')}


def board(H=H, RES=RES, LINKS=LINKS, WIRES=WIRES, F=F, cap='100µF: j13 긴 다리(+), j14 짧은 다리(−)'):
    """The breadboard of a plan as an SVG group, with its width and height. F(key) gives the extra attributes of a
    drawn item: the stage 1 check's function tags, or the stage 2 drawing's fading of what stage 1 already has."""
    n_rows = 17
    p, x0, ytop, pad = PITCH, X0, YTOP, PAD
    ys = YS
    X = lambda n: x0 + (n - 1) * p
    W = X(n_rows) + 60
    mx, my = (m * MM for m in MARGIN_MM)
    bx0, bx1 = X(1) - mx, X(n_rows) + mx
    by0 = ytop - my
    by1 = ys['j'] + my
    cap_x, cap_y, cap_r = X(CAP_AT[0]), ys['j'] + CAP_AT[1] * MM, shapes.CAP['d'] / 2 * MM
    H_ = max(by1, cap_y + cap_r) + 10
    LEG.clear()
    o = [f'<g transform="translate(0 {pad})">']
    o.append(f'<rect x="{bx0:g}" y="{by0:g}" width="{bx1-bx0:g}" height="{by1-by0:g}" rx="14" fill="#f4f2ec" stroke="#cfcac0" stroke-width="2"/>')
    o.append(f'<rect x="{bx0:g}" y="{(ys["e"]+ys["f"])/2-6:g}" width="{bx1-bx0:g}" height="12" fill="#e2ded4"/>')
    for c in COLS:
        o.append(f'<text x="{x0-30}" y="{ys[c]+5}" text-anchor="middle" font-size="14" font-weight="700" fill="#7a756b">{c}</text>')
    for n in range(1, n_rows + 1):
        # the top numbers stand clear of the wire badges beside row a's holes (up to 26 px above the row)
        o.append(f'<text x="{X(n)}" y="{ys["a"]-32}" text-anchor="middle" font-size="12" fill="#7a756b">{n}</text>')
        o.append(f'<text x="{X(n)}" y="{ys["j"]+28}" text-anchor="middle" font-size="12" fill="#7a756b">{n}</text>')
        for c in COLS:
            hole = f'{c}{n}'
            attr = F(hole) if hole in H else ''
            o.append(f'<rect x="{X(n)-5}" y="{ys[c]-5}" width="10" height="10" rx="2" fill="#2b2925" opacity="{1 if hole in H else 0.35}"{attr}/>')
    P = lambda h: (X(int(h[1:])), ys[h[0]])
    # links (on-board jumpers)
    for a, b, kind in LINKS:
        (x1, y1), (x2, y2) = P(a), P(b)
        lift = 26 + abs(x2 - x1) * 0.15
        top = min(y1, y2) - lift if a[0] in 'abcde' else max(y1, y2) + lift
        if x1 == x2:
            d = f'M{x1} {y1} L{x2} {y2}'
        else:
            d = f'M{x1} {y1} C{x1} {top} {x2} {top} {x2} {y2}'
        g = f'<g{F(f"{a}-{b}")}><path d="{d}" fill="none" stroke="{WIRE[kind]}" stroke-width="5" stroke-linecap="round"/>'
        for x, y in ((x1, y1), (x2, y2)):
            g += f'<rect x="{x-4}" y="{y-4}" width="8" height="8" fill="#888"/>'
        o.append(g + '</g>')
    # resistors
    for a, b, lab in RES:
        (x1, y1), (x2, y2) = P(a), P(b)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        g = f'<g{F(f"{a}-{b}")}><line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#9aa0a6" stroke-width="2.5"/>'
        g += f'<g transform="translate({mx} {my}) rotate({ang})"><rect x="-13" y="-6" width="26" height="12" rx="5" fill="#e6cfa3" stroke="#a88a5a"/>'
        for i, bc in enumerate(BANDS[lab]):
            g += f'<rect x="{-8+i*5}" y="-6" width="3" height="12" fill="{bc}"/>'
        g += '<rect x="8" y="-6" width="2.5" height="12" fill="#c9a24a"/></g>'
        # Label sits under the lower hole (or under the middle of a resistor lying along one row), in the
        # free band before the next row, left-aligned so neighbouring columns' labels never touch.
        lx = x2 if y2 != y1 else mx
        g += f'<text x="{lx-5}" y="{max(y1, y2)+22}" font-size="11" font-weight="700" fill="#7a4a1e">{lab}</text></g>'
        o.append(g)
    # raised part: the capacitor (legs in j13/j14, body beside them). The pot and the CdS are off the board.
    o.append(f'<g{F("cap")}><title>{cap}, 다리를 왼쪽(줄 번호가 작은 쪽)으로 구부려 몸통은 j줄 바깥쪽에 세움</title>'
             f'<circle cx="{cap_x:g}" cy="{cap_y:g}" r="{cap_r:g}" fill="none" stroke="#5b6472" stroke-width="1.5" stroke-dasharray="5 4"/>'
             f'{shapes.cap(P("j13"), P("j14"), foot=(cap_x, cap_y))}</g>')
    # external wires: a plug on the hole and a numbered badge beside it
    for hole, num in WIRES.items():
        kind = H[hole][0]
        x, y = P(hole)
        o.append(f'<g{F(hole)}><title>{num}. {hole}: {H[hole][1]}</title><rect x="{x-6}" y="{y-8}" width="12" height="16" rx="2" fill="#1b1b1b" stroke="{WIRE[kind]}" stroke-width="3"/>'
                 f'<circle cx="{x+15}" cy="{y-14}" r="10.5" fill="#fff" stroke="{WIRE[kind]}" stroke-width="2.5"/><text x="{x+15}" y="{y-10}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#151a22">{num}</text></g>')
        LEG.append((num, hole, kind, H[hole][1]))
    o.append('</g>')
    return '\n'.join(o), W + 40, H_ + pad

body, BW, BH = board()
legend = '<ol class="wires">' + ''.join(f'<li><span class="wn" style="--c:{BADGE[k]}">{n}</span><b>{h}</b> {t}</li>' for n, h, k, t in LEG) + '</ol>'
mini = f'<svg viewBox="0 0 {BW} {BH:g}" role="img" aria-label="미니 브레드보드(프로토 쉴드) 실물 배선도">{body}</svg>'
# ---- The breadboard on the proto shield, seen from above with the USB end on the left ---------------
# The shield fits the UNO one way only. The breadboard is drawn stuck on with its printed numbers upright
# from this side. UNO R3 header pins in inches from the USB end, digital header on top. The shield passes them
# up through its stacking pins: solder pads on the UNO's header lines (0.1 in from the board edge), with no socket.
# Jumpers go into a separate black female header one pitch inside each pad row (J3A at 0.2 in on the digital side,
# J0A and J1A at 1.9 in on the power and analog side). The header pitch equals the hole pitch, so the breadboard
# group is reused unscaled.
IN = 340                     # px per inch
UNO_W, UNO_H = 2.7, 2.1
TOP = [('SCL', .84), ('SDA', .94), ('AREF', 1.04), ('GND', 1.14), ('D13', 1.24), ('D12', 1.34), ('D11', 1.44),
       ('D10', 1.54), ('D9', 1.64), ('D8', 1.74)] + [(f'D{7 - i}', 1.9 + i * .1) for i in range(8)]
BOTTOM = [('', 1.1), ('IOREF', 1.2), ('RESET', 1.3), ('3V3', 1.4), ('5V', 1.5), ('GND', 1.6), ('GND', 1.7),
          ('VIN', 1.8)] + [(f'A{i}', 2.0 + i * .1) for i in range(6)]
# Per header line: its pins, out (-1 toward the digital edge, +1 toward the power/analog edge), and the y in inches of
# the pad row and of the socket row.
ROWS = ((TOP, -1, .1, .2), (BOTTOM, 1, UNO_H - .1, UNO_H - .2))
# Sockets fed from a breadboard hole: the hole text in bb.py names the UNO pin; the board GND goes to the
# first power-header GND. Sockets wired straight to a part, in the pin map's wire colours.
def from_board(holes, wires):
    out = {}
    for hole, num in wires.items():
        m = re.search(r'UNO (D\d+|A\d|5V|GND)', holes[hole][1])
        if m:
            out['GND@1.6' if m.group(1) == 'GND' else m.group(1)] = (num, WIRE[holes[hole][0]])
    return out


FROM_BOARD = from_board(H, WIRES)
DIRECT = {'D3': ('와이퍼', '#e8820c'), 'D8': ('Trig', '#2f6fd6'), 'D9': ('ESC', '#e8820c'), 'D10': ('조향', '#e8820c'),
          'D11': ('Echo', '#2f6fd6'), 'A4': ('SDA', '#1f9d55'), 'A5': ('SCL', '#1f9d55'),
          'GND@1.7': ('앞 띠', '#8a94a3'), 'GND@1.14': ('뒤 띠', '#8a94a3')}
BOARD_AT = (184, 107)        # breadboard group offset on the shield (it sits toward the far end)


def _px(v):
    """A coordinate as SVG text wants it: inch products like 2.7 * 340 come out as 918.0000000000001."""
    v = round(float(v), 1)
    return int(v) if v.is_integer() else v


def _rect(x1, y1, x2, y2, extra):
    return f'<rect x="{_px(x1)}" y="{_px(y1)}" width="{_px(x2 - x1)}" height="{_px(y2 - y1)}" {extra}/>'


LABEL_ANCHOR = {-1: 'start', 1: 'end'}      # rotated names run outward from the board edge, so a name's near end anchors


def shield(title, body=body, FROM_BOARD=FROM_BOARD, DIRECT=DIRECT, extra='', tags=None):
    """tags: socket key (GND@<x>) or name -> function tags (as bb.TAG); every socket is then drawn in a data-f group so the
    check view can fade it."""
    o = [_rect(0, 0, UNO_W * IN, UNO_H * IN, 'rx="16" fill="#1f5fa8" stroke="#163f73" stroke-width="3"'),
         _rect(-26, 130, 74, 290, 'rx="4" fill="#b7bec7" stroke="#7d8793" stroke-width="2"'),
         _rect(-12, 520, 70, 660, 'rx="4" fill="#2b2b2b"'),
         '<text x="24" y="215" text-anchor="middle" font-size="15" font-weight="700" fill="#151a22">USB</text>',
         f'<g transform="translate({BOARD_AT[0]} {BOARD_AT[1]})">{body}</g>', extra]
    # Outside the board edge, outward: a colour bar for a wire that goes from a part straight to the socket (joined to
    # its socket by a line), then the pin name. A wire from a breadboard hole is a numbered badge on its socket.
    for pins, out, ypad, ysock in ROWS:
        edge = (UNO_H if out > 0 else 0) * IN
        xs = [x for _, x in pins]
        o.append(_rect(min(xs) * IN - 17, ysock * IN - 17, max(xs) * IN + 17, ysock * IN + 17, 'rx="3" fill="#151515"'))
        for name, x in pins:
            mark = len(o)
            key = f'{name}@{x:g}' if name == 'GND' else name
            dest = FROM_BOARD.get(key) or DIRECT.get(key)
            sx, sy_pad, sy = _px(x * IN), _px(ypad * IN), _px(ysock * IN)
            if dest and not isinstance(dest[0], int):
                o.append(f'<line x1="{sx}" y1="{sy}" x2="{sx}" y2="{_px(edge + out * 8)}" stroke="{dest[1]}" stroke-width="3"/>')
            o.append(f'<circle cx="{sx}" cy="{sy_pad}" r="9" fill="#c8ccd2" stroke="#7d8793" stroke-width="2"/><circle cx="{sx}" cy="{sy_pad}" r="3" fill="#163f73"/>')
            ring = f' stroke="{dest[1]}" stroke-width="3"' if dest else ''
            o.append(f'<rect x="{sx - 8}" y="{sy - 8}" width="16" height="16" rx="2" fill="#3a3a3a"{ring}/>')
            if name:
                o.append(f'<text transform="translate({sx} {_px(edge + out * 64)}) rotate(-90)" text-anchor="{LABEL_ANCHOR[out]}" dominant-baseline="central" '
                         f'font-size="12" font-weight="700" fill="{"#151a22" if dest else "#8a94a3"}">{name}</text>')
            if dest:
                label, colour = dest
                if isinstance(label, int):
                    o.append(f'<circle cx="{sx}" cy="{sy}" r="12" fill="#fff" stroke="{colour}" stroke-width="3"/>'
                             f'<text x="{sx}" y="{sy + 4.5:g}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#151a22">{label}</text>')
                else:
                    o.append(f'<rect x="{sx - 12}" y="{_px(edge + out * 8 - (48 if out < 0 else 0))}" width="24" height="48" rx="6" fill="{colour}"/>'
                             f'<text transform="translate({sx} {_px(edge + out * 32)}) rotate(-90)" text-anchor="middle" dominant-baseline="central" '
                             f'font-size="12" font-weight="700" fill="#fff">{label}</text>')
            if tags is not None:
                o[mark:] = [f'<g data-f="{tags.get(key, tags.get(name, ""))}">' + ''.join(o[mark:]) + '</g>']
    return (f'<svg viewBox="-40 -130 {_px(UNO_W * IN + 60)} {_px(UNO_H * IN + 260)}" role="img" aria-label="{title}">'
            + '\n'.join(o) + '</svg>')


shield_view = shield('UNO 위 프로토 쉴드와 미니 브레드보드: USB를 왼쪽에 두고 위에서 본 모습')
# The stage 1 check section's copy: every socket tagged with its function (the breadboard already is, by F).
shield1c = shield('1단계 프로토 쉴드, 고른 기능의 선만 진하게', tags=SOCKET_TAG)

# Colour key under the shield view. It names both codes because they overlap: on this drawing orange is
# servo power on a numbered badge and a servo signal on a bar.
KIND = {'sig': ('노랑', '신호'), 'led': ('초록', 'LED +'), 'gnd': ('진회색', 'GND'), 'v5': ('빨강', '5V'),
        'srv': ('주황', '서보 전원'), 'sen': ('파랑', '센서')}
# The page calls the three GND sockets first/second/third: first = power header beside 5V (the breadboard's
# GND), second = next to it, third = digital header beside D13.
GND_NAME = {'GND@1.6': 'GND(첫 번째)', 'GND@1.7': 'GND(두 번째)', 'GND@1.14': 'GND(세 번째)'}
BAR = {'#e8820c': ('주황', '서보·ESC 신호'), '#2f6fd6': ('파랑', '초음파'), '#1f9d55': ('초록', 'LCD'), '#8a94a3': ('회색', '레일 띠 GND')}


def colour_key():
    sw = lambda c, t: f'<i class="sw" style="--c:{c}"></i>{t}'
    bars = {}
    for pin, (label, c) in DIRECT.items():
        bars.setdefault(c, []).append(f'{GND_NAME.get(pin, pin)} {label}')
    return ('<div class="note"><b>이 그림의 색</b>: 두 가지 규칙이 섞여 있습니다.<ul>'
            '<li>동그라미 번호(안쪽 소켓 위) = 브레드보드 구멍에서 오는 선, 선 종류별 색: '
            + ' · '.join(sw(WIRE[k], f'{n} {t}') for k, (n, t) in KIND.items()) + '</li>'
            '<li>색 막대(보드 바깥) = 부품에서 UNO 소켓으로 바로 오는 선, 핀 배선도의 색: '
            + ' · '.join(sw(c, f'{BAR[c][0]} {BAR[c][1]} ({", ".join(v)})') for c, v in bars.items()) + '</li>'
            '</ul>그래서 이 그림에서 주황은 서보 신호(색 막대 D3·D9·D10)와 서보 전원(동그라미 23~25)을 둘 다 뜻합니다. '
            '동그라미 번호의 색 규칙은 위 미니 브레드보드 그림과 아래 "번호별로 꽂는 것" 목록에서도 같습니다.</div>')


# ---- stage 2: the same drawings with bb2's plan; what stage 1 already has is faded -------------------------------
fade = lambda key: '' if key in bb2.NEW else ' style="opacity:.3"'
body2, BW2, BH2 = board(bb2.H, bb2.RES, bb2.LINKS, bb2.WIRES, fade, '470µF(100µF 자리): j13 긴 다리(+), j14 짧은 다리(−)')
mini2 = f'<svg viewBox="0 0 {BW2} {BH2:g}" role="img" aria-label="2단계 미니 브레드보드 실물 배선도: 새로 꽂는 것만 진하게">{body2}</svg>'
DIRECT2 = {k: v for k, v in DIRECT.items() if k not in bb2.DIRECT_DROP} | bb2.DIRECT_ADD
JACK = ('<text x="-34" y="690" font-size="14" font-weight="700" fill="#e8820c">AA 9V 플러그</text>'
        '<rect x="-14" y="518" width="86" height="144" rx="5" fill="none" stroke="#e8820c" stroke-width="3" stroke-dasharray="7 5"/>')
shield2 = shield('2단계 프로토 쉴드: USB를 왼쪽에 두고 위에서 본 모습, 2단계에 바뀌는 소켓 표시', body2,
                 from_board(bb2.H, bb2.WIRES), DIRECT2, JACK)
# The stage 2 check section's copy: the same plan, every item drawn solid and tagged with its stage 2 function.
body2c, _, _ = board(bb2.H, bb2.RES, bb2.LINKS, bb2.WIRES, lambda key: f' data-f="{bb2.TAG2.get(key, "")}"',
                     '470µF(100µF 자리): j13 긴 다리(+), j14 짧은 다리(−)')
# The check section's copy of the shield view: every socket and the breadboard on it tagged with its stage 2 function.
shield2c = shield('2단계 프로토 쉴드, 고른 기능의 선만 진하게', body2c, from_board(bb2.H, bb2.WIRES), DIRECT2,
                  f'<g data-f="aa">{JACK}</g>', tags=bb2.SOCKET_TAG2)
legend2 = '<ol class="wires">' + ''.join(f'<li><span class="wn" style="--c:{BADGE[k]}">{n}</span><b>{h}</b> {t}</li>'
                                         for n, h, k, t in LEG if h in bb2.ADDED) + '</ol>'
if __name__ == '__main__':
    open(sys.argv[1], 'w', encoding='utf-8').write('\n@@SPLIT@@\n'.join((mini, legend, shield_view, colour_key(), mini2, legend2, shield2, shield1c, shield2c)))
