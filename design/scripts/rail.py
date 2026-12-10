# Front and rear GND rail strips (the kit 830 breadboard's two edge strips, used whole) with lamp positions, drawn to
# scale in Y (4.4 px per mm; left of the picture is the car's left, as seen from the driver's seat) from the body's
# face marks. Positions are Y in mm; strip heights H are the plan's [p] values for the body as cover.py places it;
# the 3D view takes them from here (model3d_data.py).
# This file also decides which strip hole each thing plugs into (HOLES, assign); the 3D view reads the same through
# model3d_data.py.
import sys
PX = 4.4
MID = 410
HALF = 82.5         # half the strip's length
PITCH = 2.54
# Each line of the strip has 50 holes in ten groups of five with one pitch left empty between groups, the 59-pitch
# span centred on the strip (kit photo: inputs/photos/kit/kit-breadboard-830.jpg) [b]. Left end first.
HOLES = [round((29 - p) * PITCH, 2) for p in range(59) if p % 6 != 5]
# items: (Y, label, colour, kind, function tags[, key]); kind is 'led' | 'pin' | 'jumper'. A lamp's short leg (-) is at
# Y - 1.27, the long leg (+) at Y + 1.27; its leg bends to the nearest hole. 'jumper' is a lamp under the strip, out
# of its short leg's reach: a female jumper on that leg plugs into the hole nearest 2.5 mm to its left. A pin's key
# names it for the 3D view; a lamp is keyed by its Y. Tags follow TAG in bb.py: a plain id is the function's own
# item, '~id' a shared GND path it relies on.
W = '#f2f2ee'; Y = '#f2c200'; R = '#e0393e'; G = '#3b3f46'
FRONT = {
    'title': '앞 레일 띠: 통째로 약 165mm (덮개 앞면 안쪽)',
    'note': '왼쪽 → 오른쪽은 운전석에서 본 방향입니다. 덮개 앞면을 안쪽에서 보며 꽂을 때도 그림과 같습니다.', 'tags': 'gnd ~head ~turn', 'top': 82, 'bottom': 73,
    'holes': [(13, 69.1, 16.5), (-13, 69.1, 16.5), (0, 84.8, 10.1)],
    'items': [(74.5, '깜빡이 왼', Y, 'led', 'turn gnd'), (63.5, '전조등 왼', W, 'led', 'head gnd'),
              (-63.5, '전조등 오른', W, 'led', 'head gnd'), (-69, 'UNO GND', G, 'pin', '', 'gnd'), (-74.5, '깜빡이 오른', Y, 'led', 'turn gnd')]}
REAR = {
    'title': '뒤 레일 띠: 통째로 약 165mm (덮개 뒷면 안쪽, 가운데 열린 곳 앞을 건너감)',
    'note': '왼쪽 → 오른쪽은 운전석에서 본 방향입니다. 덮개 뒷면을 안쪽에서 보며 꽂으면 그림과 좌우가 반대라 1번이 오른쪽 끝입니다.', 'tags': 'gnd ~tail ~turn ~sonar ~rev ~buzz', 'top': 78, 'bottom': 69,
    'opening': (42.5, -41.5),
    'items': [(75, '깜빡이 왼', Y, 'led', 'turn gnd'), (63.5, '미등 왼', R, 'led', 'tail gnd'), (65, 'UNO GND', G, 'pin', '', 'gnd'),
              (68, '초음파 Gnd', G, 'pin', 'sonar gnd', 'sonar'), (-50, '부저 −', G, 'pin', 'buzz gnd', 'buzz'),
              (-63.5, '미등 오른', R, 'led', 'tail gnd'), (-74, '깜빡이 오른', Y, 'led', 'turn gnd'), (-59.5, '후진등', W, 'jumper', 'rev gnd')]}
AIM = {'led': -1.27, 'jumper': 2.5, 'pin': 0}     # where each kind would plug before it is moved onto a hole
x = lambda yy: MID - yy * PX


def assign(spec):
    """[(item, hole Y, hole number counted from the left end)]: each item on the hole nearest its aim, a tie going
    toward the middle. Two items never share a hole."""
    out = []
    for it in spec['items']:
        aim = it[0] + AIM[it[3]]
        h = min(HOLES, key=lambda q: (round(abs(q - aim), 6), abs(q)))
        out.append((it, h, HOLES.index(h) + 1))
    assert len({h for _, h, _ in out}) == len(out), spec['title']
    return out


def keyed(spec):
    """{key: hole Y} for the 3D view."""
    return {(it[5] if len(it) > 5 else f'{it[0]:g}'): h for it, h, _ in assign(spec)}


def strip(y0, spec):
    """One strip drawn with its top edge at y0."""
    o = [f'<text x="20" y="{y0-160}" font-size="15" font-weight="700" fill="var(--ink)">{spec["title"]}</text>'
         f'<text x="20" y="{y0-142}" font-size="12" fill="var(--ink)">{spec["note"]}</text>']
    t0, t1 = y0, y0 + (spec['top'] - spec['bottom']) * PX
    row, prow = t0 + 12, t0 + 12 + PITCH * PX            # the - line's holes, the + line's
    if 'opening' in spec:
        a, b = spec['opening']
        o.append(f'<g data-f="{spec["tags"]}"><rect x="{x(a)}" y="{y0-4}" width="{(a-b)*PX}" height="176" fill="none" stroke="var(--mute)" stroke-width="1.5" stroke-dasharray="5 4"/>'
                 f'<text x="{x((a+b)/2)}" y="{y0+96}" text-anchor="middle" font-size="12" fill="var(--mute)">뒷면 가운데 열린 곳 (폭 84mm,</text>'
                 f'<text x="{x((a+b)/2)}" y="{y0+112}" text-anchor="middle" font-size="12" fill="var(--mute)">바닥 가장자리에서 위로 100mm)</text>'
                 f'<text x="{x((a+b)/2)}" y="{y0+134}" text-anchor="middle" font-size="12" fill="var(--mute)">띠는 이 앞을 건너가고 양 끝만 붙임</text></g>')
    o.append(f'<g data-f="{spec["tags"]}"><rect x="{x(HALF)}" y="{t0}" width="{2*HALF*PX}" height="{t1-t0}" rx="4" fill="#f4f2ec" stroke="#cfcac0" stroke-width="1.5"/>'
             f'<line x1="{x(HALF)+3}" y1="{t0+5}" x2="{x(-HALF)-3}" y2="{t0+5}" stroke="#2f6fd6" stroke-width="2"/>'
             f'<line x1="{x(HALF)+3}" y1="{t1-5}" x2="{x(-HALF)-3}" y2="{t1-5}" stroke="#d9363e" stroke-width="2" opacity=".35"/>'
             + ''.join(f'<rect x="{x(h)-2.5}" y="{row-2.5}" width="5" height="5" fill="#2b2925"/><rect x="{x(h)-2.5}" y="{prow-2.5}" width="5" height="5" fill="#2b2925" opacity=".3"/>' for h in HOLES)
             + '</g>')
    ytop = lambda h: t0 + (spec['top'] - h) * PX
    for yy, hh, dia in spec.get('holes', []):        # stage 2 holes the strip passes over, drawn to scale
        o.append(f'<circle cx="{x(yy)}" cy="{ytop(hh)}" r="{dia / 2 * PX}" fill="none" stroke="var(--mute)" stroke-width="1.5" stroke-dasharray="5 4"/>')
    if 'holes' in spec:
        o.append(f'<text x="{MID}" y="{ytop(min(h - d / 2 for _, h, d in spec["holes"])) + 16}" text-anchor="middle" font-size="12" fill="var(--mute)">점선 = 2단계 초음파·카메라 구멍 (1단계에는 비어 있음, 띠가 가장자리를 조금 가림)</text>')
    pins = leds = 0
    nums = []          # hole numbers, drawn last so no wire crosses them
    for (yy, name, col, kind, tags, *_), h, n in assign(spec):
        tag = tags or spec['tags']
        xh = x(h)
        nums.append(f'<text x="{xh}" y="{t1 + 12}" text-anchor="middle" font-size="10" font-weight="700" fill="#2f6fd6" stroke="#fff" stroke-width="3" paint-order="stroke" data-f="{tag}">{n}</text>')
        if kind == 'pin':
            o.append(f'<g data-f="{tag}"><rect x="{xh-6}" y="{row-8}" width="12" height="20" rx="2" fill="#1b1b1b" stroke="{col}" stroke-width="2.5"/></g>'
                     f'<text x="{xh}" y="{t1 + 26 + 13 * (pins % 3)}" text-anchor="middle" font-size="11" fill="var(--ink)" data-f="{tag}">{n}번 {name}</text>')
            pins += 1
            continue
        xs, xl = x(yy - 1.27), x(yy + 1.27)
        if kind == 'jumper':     # under the strip: both legs straight down, a female jumper from the short leg up to the strip
            yl = t1 + 100
            o.append(f'<g data-f="{tag}"><path d="M{xs} {yl-34} C{xs} {yl-60} {xh} {row+40} {xh} {row+8}" fill="none" stroke="{G}" stroke-width="3"/>'
                     f'<rect x="{xh-6}" y="{row-8}" width="12" height="20" rx="2" fill="#1b1b1b" stroke="{G}" stroke-width="2.5"/>'
                     f'<rect x="{xs-6}" y="{yl-34}" width="12" height="20" rx="2" fill="#1b1b1b" stroke="var(--mute)"/>'
                     f'<line x1="{xs}" y1="{yl-14}" x2="{xs}" y2="{yl}" stroke="#9aa0a6" stroke-width="2.5"/><line x1="{xl}" y1="{yl-4}" x2="{xl}" y2="{yl+16}" stroke="#9aa0a6" stroke-width="2.5"/>'
                     f'<circle cx="{(xs+xl)/2}" cy="{yl+2}" r="9" fill="{col}" stroke="#555"/><rect x="{xl-6}" y="{yl+16}" width="12" height="20" rx="2" fill="#1b1b1b" stroke="var(--mute)"/>'
                     f'<text x="{xl+12}" y="{yl+34}" font-size="11" fill="var(--ink)">{name} +</text>'
                     f'<text x="{xs+12}" y="{yl-22}" font-size="11" fill="var(--ink)">{name} − (암 점퍼)</text></g>')
            continue
        yt = row - 4 - 58 - 20 * (leds % 2)      # neighbouring lamps are drawn at two heights so their labels do not touch
        leds += 1
        o.append(f'<g data-f="{tag}"><path d="M{xs} {yt} V{row-16} L{xh} {row-6} V{row}" fill="none" stroke="#9aa0a6" stroke-width="2.5" stroke-linejoin="round"/>'
                 f'<line x1="{xl}" y1="{yt-4}" x2="{xl}" y2="{yt-22}" stroke="#9aa0a6" stroke-width="2.5"/>'
                 f'<circle cx="{(xs+xl)/2}" cy="{yt-2}" r="9" fill="{col}" stroke="#555"/><rect x="{xl-6}" y="{yt-46}" width="12" height="22" rx="2" fill="#1b1b1b" stroke="var(--mute)"/>'
                 f'<text x="{xl}" y="{yt-52}" text-anchor="middle" font-size="11" fill="var(--ink)">{name} +</text></g>')
    return '\n'.join(o + nums)


def order(spec):
    """Items left to right with their hole numbers, for the part card."""
    return ' · '.join(f'{n}번 {it[1]}' for it, _, n in sorted(assign(spec), key=lambda a: a[2]))


if __name__ == '__main__':
    svg = f'<svg id="rails" viewBox="0 0 820 715" role="img" aria-label="앞뒤 GND 레일 띠와 램프 위치">{strip(190, FRONT)}\n{strip(480, REAR)}</svg>'
    open(sys.argv[1], 'w', encoding='utf-8').write(svg)
