# Kit parts drawn as solids. The capacitor stands on a board, seen from the front and above, so it reads as a thing
# that stands on the board rather than a mark printed on it: the breadboard drawing (real.py) and its part card
# (parts.py) both use it, so it looks the same everywhere. It takes the board points its legs go into, a scale, and
# rise: how much leg shows between the board and the body, in unscaled px (short on the board, where the legs are
# pushed in; long on a card, where the part is loose). The body stands up the page from its legs. The CdS (card only)
# is drawn the same way. The pot is not on the breadboard: it is drawn to scale, for its card only. The markup has no ids,
# because one drawing appears several times on the page.
import math

STEEL = '#9aa0a6'


def _leg(x1, y1, x2, y2, s):
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{STEEL}" stroke-width="{2.5 * s:g}" stroke-linecap="round"/>'


def _cylinder(x, y_top, r, ry, h, side, top, stroke, s):
    """Upright cylinder: top ellipse centred at (x, y_top), side running h down from it."""
    return (f'<path d="M{x - r:g} {y_top:g} V{y_top + h:g} A{r:g} {ry:g} 0 0 0 {x + r:g} {y_top + h:g} V{y_top:g} Z" '
            f'fill="{side}" stroke="{stroke}" stroke-width="{s:g}"/>'
            f'<ellipse cx="{x:g}" cy="{y_top:g}" rx="{r:g}" ry="{ry:g}" fill="{top}" stroke="{stroke}" stroke-width="{s:g}"/>')


# Real sizes in mm, read by the 3D view through model3d_data.py. Pot: KLS WH148-1A-2, the kit's 16 mm rotary B10K.
# Mounting face = the plate the bushing comes out of; depth is measured from the back of the case to it.
POT = {'case_d': 17, 'depth': 9.2, 'pins_back': 3.8, 'axis_to_shoulder': 12.5, 'pin_w': 1, 'pin_l': 4, 'pin_t': .4,
       'pin_pitch': 5, 'block_w': 15, 'bushing_d': 7, 'bushing_l': 6.2, 'shaft_d': 6, 'shaft_l': 15}
CAP = {'d': 8, 'h': 11.5, 'lead_gap': 3.5}      # kit 100 uF / 50 V electrolytic; lead gap [a]
BRASS, BRASS_EDGE = '#c9a24a', '#8a6a22'        # the pot's case
PHENOLIC, PHENOLIC_EDGE = '#c8742a', '#8a4a16'  # its terminal block
METAL, METAL_EDGE = '#c4c9cf', '#7f868f'
DIM = '#5b6472'


def _dim(x1, x2, y, text, s=1.0, dy=-5):
    """Horizontal dimension line from x1 to x2 at height y, with end ticks and its value above (dy < 0) or below it."""
    t = 3 * s
    ticks = ''.join(f'<line x1="{x:g}" y1="{y - t:g}" x2="{x:g}" y2="{y + t:g}" stroke="{DIM}" stroke-width="{s:g}"/>' for x in (x1, x2))
    return (f'<line x1="{x1:g}" y1="{y:g}" x2="{x2:g}" y2="{y:g}" stroke="{DIM}" stroke-width="{s:g}"/>{ticks}'
            f'<text x="{(x1 + x2) / 2:g}" y="{y + dy:g}" text-anchor="middle" font-size="{11 * s:g}" fill="{DIM}">{text}</text>')


def pot(cx, cy, k, labels=True):
    """The pot seen from the shaft end with its pins down, as in the pin numbering 1, 2, 3 from left to right:
    the round brass case (17 mm) faces the viewer with the bushing and shaft on it; the phenolic terminal
    block sits behind the case and shows only below it, with the three flat pins pointing down. (cx, cy) is the
    shaft axis, k pixels per mm."""
    g = POT
    r, sh, pl = g['case_d'] / 2 * k, g['axis_to_shoulder'] * k, g['pin_l'] * k
    o = (f'<rect x="{cx - g["block_w"] / 2 * k:g}" y="{cy + r - 2 * k:g}" width="{g["block_w"] * k:g}" height="{sh - r + 2 * k:g}" fill="{PHENOLIC}" stroke="{PHENOLIC_EDGE}" stroke-width="{.8:g}"/>')
    for i in (-1, 0, 1):
        x = cx + i * g['pin_pitch'] * k
        o += (f'<rect x="{x - g["pin_w"] / 2 * k:g}" y="{cy + sh:g}" width="{g["pin_w"] * k:g}" height="{pl:g}" fill="{METAL}" stroke="{METAL_EDGE}" stroke-width=".8"/>'
              f'<circle cx="{x:g}" cy="{cy + sh - 1.2 * k:g}" r="{.7 * k:g}" fill="{PHENOLIC_EDGE}"/>')
        if labels:
            o += f'<text x="{x:g}" y="{cy + sh + pl + 15:g}" text-anchor="middle" font-size="14" font-weight="700" fill="#151a22">{i + 2}</text>'
    o += f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{BRASS}" stroke="{BRASS_EDGE}" stroke-width="1.5"/>'
    o += f'<circle cx="{cx:g}" cy="{cy:g}" r="{g["bushing_d"] / 2 * k:g}" fill="{METAL}" stroke="{METAL_EDGE}" stroke-width="1.2"/>'
    o += f'<circle cx="{cx:g}" cy="{cy:g}" r="{g["shaft_d"] / 2 * k:g}" fill="#d3d7dc" stroke="{METAL_EDGE}" stroke-width="1.2" stroke-dasharray="{.6 * k:g} {.6 * k:g}"/>'
    o += f'<line x1="{cx - 1.6 * k:g}" y1="{cy:g}" x2="{cx + 1.6 * k:g}" y2="{cy:g}" stroke="#5d636b" stroke-width="{.5 * k:g}" stroke-linecap="round"/>'
    return o


def pot_side(x0, cy, k):
    """The same pot from the side, shaft to the right and pins down, with the sizes the layout rests on. The big
    case is behind the pins: the pin row is 3.8 behind the mounting face, so the case reaches 5.4 further
    back, away from the shaft. x0 is the back of the case, cy the shaft axis, k pixels per mm."""
    g = POT
    xf = x0 + g['depth'] * k                       # mounting face
    xp = xf - g['pins_back'] * k                   # pin row
    r, sh = g['case_d'] / 2 * k, g['axis_to_shoulder'] * k
    br, shr = g['bushing_d'] / 2 * k, g['shaft_d'] / 2 * k
    o = f'<rect x="{xp - 1.5 * k:g}" y="{cy + r - 2 * k:g}" width="{3 * k:g}" height="{sh - r + 2 * k:g}" fill="{PHENOLIC}" stroke="{PHENOLIC_EDGE}" stroke-width=".8"/>'
    o += f'<rect x="{xp - g["pin_t"] / 2 * k:g}" y="{cy + sh:g}" width="{g["pin_t"] * k:g}" height="{g["pin_l"] * k:g}" fill="{METAL}" stroke="{METAL_EDGE}" stroke-width=".8"/>'
    o += f'<rect x="{xf:g}" y="{cy - shr:g}" width="{g["shaft_l"] * k:g}" height="{2 * shr:g}" fill="#d3d7dc" stroke="{METAL_EDGE}" stroke-width="1"/>'
    o += f'<rect x="{xf:g}" y="{cy - br:g}" width="{g["bushing_l"] * k:g}" height="{2 * br:g}" fill="{METAL}" stroke="{METAL_EDGE}" stroke-width="1"/>'
    o += f'<rect x="{x0:g}" y="{cy - r:g}" width="{g["depth"] * k:g}" height="{2 * r:g}" rx="2" fill="{BRASS}" stroke="{BRASS_EDGE}" stroke-width="1.5"/>'
    yb = cy + sh + g['pin_l'] * k + 22
    o += _dim(x0, xp, yb, f'{g["depth"] - g["pins_back"]:.1f}', dy=14) + _dim(xp, xf, yb, f'{g["pins_back"]}', dy=14)
    o += _dim(x0, xf, yb + 24, f'{g["depth"]}', dy=14)
    yt = cy - r - 12
    o += _dim(xf, xf + g['bushing_l'] * k, yt, f'{g["bushing_l"]}') + _dim(xf, xf + g['shaft_l'] * k, yt - 22, f'{g["shaft_l"]}')
    return o


def cap(plus, minus, s=1.0, rise=5, foot=None):
    """Electrolytic capacitor standing on its two legs (the kit's: black, aluminium top); the light stripe
    with minus signs faces the - leg. foot = (x, y) puts the base centre elsewhere than over the legs' holes, with
    the legs bent to reach it."""
    (xp, yp), (xn, yn) = plus, minus
    d = 1 if xn >= xp else -1             # stripe side
    xm, yb = foot or ((xp + xn) / 2, min(yp, yn) - rise * s)
    r, h = 11 * s, 24 * s
    ry = r * .42
    yt = yb - h
    o = ''
    o += _leg(xm - d * 4 * s, yb, xp, yp, s) + _leg(xm + d * 4 * s, yb, xn, yn, s)
    o += _cylinder(xm, yt, r, ry, h, '#26282c', '#c4c9cf', '#111214', s)
    xs = xm + d * r * .3                  # stripe edge; it follows the bottom rim down to the edge
    rim = yb + ry * math.sqrt(1 - .3 ** 2)
    sweep = 1 if d > 0 else 0
    o += (f'<path d="M{xs:g} {yt + rim - yb:g} A{r:g} {ry:g} 0 0 {1 - sweep} {xm + d * r:g} {yt:g} V{yb:g} A{r:g} {ry:g} 0 0 {sweep} {xs:g} {rim:g} Z" '
          f'fill="#b9bec6" stroke="#111214" stroke-width="{.6 * s:g}"/>')
    for k in (.35, .75):
        o += f'<text x="{xm + d * r * .66:g}" y="{yt + h * k + 4 * s:g}" text-anchor="middle" font-size="{10 * s:g}" font-weight="700" fill="#26282c">−</text>'
    o += f'<text x="{xm - d * r * .35:g}" y="{yt + h * .55 + 4 * s:g}" text-anchor="middle" font-size="{11 * s:g}" font-weight="700" fill="#fff">+</text>'
    return o


def cds(a, b, s=1.0, rise=12):
    """Light sensor: a flat round head on two legs, its winding track facing up."""
    (x1, y1), (x2, y2) = a, b
    xm, y = (x1 + x2) / 2, min(y1, y2)
    r, th = 12 * s, 4 * s
    ry = r * .55
    yc = y - rise * s - th - ry * .5      # centre of the top face
    o = ''
    o += _leg(xm - 4 * s, y - rise * s, x1, y1, s) + _leg(xm + 4 * s, y - rise * s, x2, y2, s)
    o += _cylinder(xm, yc, r, ry, th, '#c9a85a', '#f3e2b0', '#a8802a', s)
    w = r * .6
    o += (f'<path d="M{xm - w:g} {yc - ry * .5:g} H{xm + w:g} V{yc:g} H{xm - w:g} V{yc + ry * .5:g} H{xm + w:g}" '
          f'fill="none" stroke="#b5452a" stroke-width="{1.4 * s:g}"/>')
    return o
