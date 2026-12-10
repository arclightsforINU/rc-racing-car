# Stage 1 breadboard plan (holes, resistors, on-board jumpers, function tags) shared by the drawing
# scripts; run directly, it writes the hole table for design/index.html.
import re
import sys
COLS = 'abcdefghij'
# hole -> (kind, meaning)
H = {}
def h(hole, kind, text): H[hole] = (kind, text)
# LED rows in the f-j half: front cluster 1-4, rear cluster 5-9, so each bundle leaves from adjacent holes.
# A signal row r in the a-e half feeds row r (e->f) and r+1 (d->f) in the f-j half. D7 straddles the front/rear
# boundary; D4 cannot, so its rear lamp gets its own row via one on-board jumper.
RES = []  # (from, to, label)
def led(sig_hole, row, name):
    RES.append((sig_hole, f'f{row}', '330Ω'))
    h(sig_hole, 'sig', f'330Ω → f{row}')
    h(f'f{row}', 'led', f'330Ω ({sig_hole}에서)')
    h(f'j{row}', 'led', f'{name} LED 긴 다리(+)')
h('a1', 'sig', 'UNO D5에서 오는 선'); led('e1', 1, '전조등 왼쪽'); led('d1', 2, '전조등 오른쪽')
h('a3', 'sig', 'UNO D4에서 오는 선'); h('b3', 'sig', '점퍼 → a6'); led('e3', 3, '앞 왼쪽 깜빡이')
h('a4', 'sig', 'UNO D7에서 오는 선'); led('e4', 4, '앞 오른쪽 깜빡이'); led('d4', 5, '뒤 오른쪽 깜빡이')
h('a6', 'sig', '점퍼 ← b3 (D4)'); led('e6', 6, '뒤 왼쪽 깜빡이')
h('a7', 'sig', 'UNO D6에서 오는 선'); led('e7', 7, '미등 왼쪽'); led('d7', 8, '미등 오른쪽')
h('a9', 'sig', 'UNO D13에서 오는 선'); led('e9', 9, '후진등')
D = ' (브레드보드에 직접)'
# The pot lies off the breadboard; a male-female jumper runs from each of these holes to one of its pins. Pins are
# numbered seen from the shaft end with the pins down: 1 left, 2 middle (the wiper), 3 right, so turning clockwise
# raises A0 (pin 3 on 5V, pin 1 on GND).
POT_PINS = {'a14': 1, 'a12': 2, 'a10': 3}
POT_SIDE = {1: '왼쪽', 2: '가운데', 3: '오른쪽'}
pot_text = lambda hole: f'가변저항 핀 {POT_PINS[hole]}({POT_SIDE[POT_PINS[hole]]})에 가는 선'
h('a10', 'v5', pot_text('a10')); h('b10', 'v5', 'UNO 5V에서 오는 선'); h('c10', 'v5', '초음파 VCC'); h('d10', 'v5', 'LCD VCC'); h('e10', 'v5', '조도 센서 다리로 가는 선')
h('b11', 'sen', '→ UNO A2'); h('c11', 'sen', '10kΩ → c14 (눕혀 꽂음)'); h('e11', 'sen', '조도 센서 다리로 가는 선')
RES.append(('c11', 'c14', '10kΩ'))
h('a12', 'sen', pot_text('a12')); h('b12', 'sen', '→ UNO A0')
h('a14', 'gnd', pot_text('a14')); h('b14', 'gnd', 'UNO GND에서 오는 선'); h('c14', 'gnd', '10kΩ (c11에서)'); h('d14', 'gnd', 'LCD GND'); h('e14', 'gnd', '점퍼 → f14 (서보 GND 줄)')
h('b15', 'sig', 'UNO A1에서 오는 선'); h('e15', 'sig', '220Ω → f15')
RES.append(('e15', 'f15', '220Ω'))
h('f13', 'srv', 'ESC 빨강'); h('g13', 'srv', '조향 서보 빨강'); h('h13', 'srv', '와이퍼 SG90 빨강'); h('j13', 'srv', '100µF 긴 다리(+)' + D)
h('f14', 'gnd', '점퍼 ← e14'); h('g14', 'gnd', 'ESC 검정'); h('h14', 'gnd', '조향 서보 검정'); h('i14', 'gnd', '와이퍼 SG90 갈색'); h('j14', 'gnd', '100µF 짧은 다리(−)' + D)
h('f15', 'sig', '220Ω (e15에서)'); h('j15', 'sig', '부저 + (뒤 레일 띠의 부저로)')
LINKS = [('b3', 'a6', 'sig'), ('e14', 'f14', 'gnd')]
# Badge colour of each hole kind, as in the list "번호별로 꽂는 것".
BADGE = {'sig': 'var(--yl)', 'led': 'var(--gn)', 'gnd': '#5b6472', 'v5': 'var(--rd)', 'srv': 'var(--or)', 'sen': 'var(--bl)', 'pu': 'var(--pu)'}
# Wires that leave the board, numbered as in the drawings' badges and the list "번호별로 꽂는 것":
# left half first, then by row and column, except the pot's three jumpers: numbers 1-29 are already in use on the
# car and in the notes, so the jumpers added later (pot 30-32, CdS 33-34) take the next numbers instead of renumbering. hole -> number, in number order.
LATE = ('a10', 'a12', 'a14', 'e10', 'e11')
def _leaves(text):
    return not ('점퍼' in text or '직접' in text or re.match(r'\d+k?Ω', text) or 'µF' in text)
WIRES = {hole: n for n, hole in enumerate(sorted((h for h, (_, t) in H.items() if _leaves(t)),
                                                 key=lambda h: (LATE.index(h) + 1 if h in LATE else 0, h[0] not in 'abcde', int(h[1:]), h[0])), 1)}

# Function tags for the stage 1 check section: which drawn items each function's circuit uses.
# A plain id marks the function's own item; '~id' marks a shared 5V/GND/servo-power item it relies on.
# Keys: holes, 'from-to' for resistors and on-board jumpers, and the parts 'pot' and 'cds' (3D only: neither is on
# the breadboard) and 'cap'.
TAG = {}
def tag(tokens, *keys):
    for k in keys:
        TAG[k] = tokens
SRV = ' ~esc ~steer ~wiper'
tag('head', 'a1', 'd1', 'e1', 'f1', 'f2', 'j1', 'j2', 'e1-f1', 'd1-f2')
tag('turn', 'a3', 'b3', 'e3', 'f3', 'j3', 'a6', 'e6', 'f6', 'j6', 'a4', 'd4', 'e4', 'f4', 'f5', 'j4', 'j5',
    'b3-a6', 'e3-f3', 'e6-f6', 'e4-f4', 'd4-f5')
tag('tail', 'a7', 'd7', 'e7', 'f7', 'f8', 'j7', 'j8', 'e7-f7', 'd7-f8')
tag('rev', 'a9', 'e9', 'f9', 'j9', 'e9-f9')
tag('buzz', 'b15', 'e15', 'f15', 'j15', 'e15-f15')
tag('v5 ~sonar ~lcd ~pot ~cds', 'b10')
tag('pot v5', 'a10'); tag('sonar v5', 'c10'); tag('lcd v5', 'd10'); tag('cds v5', 'e10')
tag('pot', 'a12', 'b12', 'pot')
tag('cds', 'e11', 'b11', 'c11', 'c11-c14', 'cds')
tag('pot gnd', 'a14'); tag('cds gnd', 'c14'); tag('lcd gnd', 'd14')
tag('gnd ~pot ~cds ~lcd' + SRV, 'b14')
tag('gnd' + SRV, 'e14', 'f14', 'e14-f14', 'j14', 'cap')
tag(SRV.strip(), 'j13')
# The same for the UNO sockets in the shield view (real.py shield), by socket name; the three GND sockets by
# their key there (GND@<x>): the first feeds the breadboard, the second the front rail strip, the third the rear one.
SOCKET_TAG = {'D0': 'usb', 'D1': 'usb', 'D3': 'wiper', 'D4': 'turn', 'D5': 'head', 'D6': 'tail', 'D7': 'turn',
              'D8': 'sonar', 'D9': 'esc', 'D10': 'steer', 'D11': 'sonar', 'D13': 'rev',
              'A0': 'pot', 'A1': 'buzz', 'A2': 'cds', 'A4': 'lcd', 'A5': 'lcd', '5V': TAG['b10'],
              'GND@1.6': TAG['b14'], 'GND@1.7': 'gnd ~head ~turn', 'GND@1.14': 'gnd ~tail ~turn ~sonar ~rev ~buzz'}
tag('esc ~steer ~wiper', 'f13')
tag('esc gnd', 'g14'); tag('steer', 'g13'); tag('steer gnd', 'h14'); tag('wiper', 'h13'); tag('wiper gnd', 'i14')
assert set(H) <= set(TAG) and all(f'{a}-{b}' in TAG for a, b, *_ in RES + LINKS)

LEFT = {1: 'D5 전조등', 3: 'D4 왼쪽 깜빡이', 4: 'D7 오른쪽 깜빡이', 6: 'D4 (뒤 왼쪽)', 7: 'D6 미등·브레이크', 9: 'D13 후진등', 10: '5V', 11: 'A2 조도 센서', 12: 'A0 가변저항', 14: 'GND', 15: 'A1 부저'}
RIGHT = {1: '앞: 전조등 왼쪽 +', 2: '앞: 전조등 오른쪽 +', 3: '앞: 왼쪽 깜빡이 +', 4: '앞: 오른쪽 깜빡이 +', 5: '뒤: 오른쪽 깜빡이 +', 6: '뒤: 왼쪽 깜빡이 +', 7: '뒤: 미등 왼쪽 +', 8: '뒤: 미등 오른쪽 +', 9: '뒤: 후진등 +', 13: '서보 + 줄 (ESC 빨강, 100µF +)', 14: '서보 GND 줄 (100µF −)', 15: '부저 +'}
# table rows: strip-by-strip
def strip(side, r):
    cols = 'abcde' if side == 'L' else 'fghij'
    return [(f'{c}{r}', H[f'{c}{r}'][1]) for c in cols if f'{c}{r}' in H]
def table():
    rows = []
    for r in range(1, 18):
        for side, names in (('L', LEFT), ('R', RIGHT)):
            if r in names:
                cells = ' · '.join(f'<b>{hh}</b> {t}' for hh, t in strip(side, r))
                span = f'{"a~e" if side == "L" else "f~j"} {r}'
                rows.append(f'<tr><td class="n">{span}</td><td>{names[r]}</td><td>{cells}</td></tr>')
    return '<table><thead><tr><th>줄</th><th>역할</th><th>구멍별로 꽂는 것</th></tr></thead><tbody>\n' + '\n'.join(rows) + '\n</tbody></table>'

if __name__ == '__main__':
    open(sys.argv[1], 'w', encoding='utf-8').write(table())
