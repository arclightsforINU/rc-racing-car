# Reads the laser-cut part SVGs of the body (inputs/cover_v5): one file per part, true-size mm, layers
# told apart by stroke colour. Gives each part's outline, inner cut-outs, kerf slits, edge slots and the
# material of the sheet it is cut from. Curves are flattened to polylines.
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from shapely.geometry import LineString, Polygon

ROOT = Path(__file__).resolve().parents[2] / 'inputs' / 'cover_v5'
LAYER = {'#ff0000': 'cut', '#000000': 'label', '#00a000': 'engrave', '#0000ff': 'optional'}
MATERIAL = {'A3': 'acrylic3', 'MDF': 'mdf3', 'A2': 'acrylic2'}   # sheet file prefix -> material
CLOSE = 0.05        # mm: an open subpath whose ends are this close counts as closed
STEPS = 16          # segments per flattened curve
NS = '{http://www.w3.org/2000/svg}'
TOKEN = re.compile(r'[MLHVCSQTAZmlhvcsqtaz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')
ARGS = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'S': 4, 'Q': 4, 'T': 2, 'A': 7, 'Z': 0}


def _bezier(pts, n=STEPS):
    """Points along a Bezier curve of any degree (de Casteljau), start point excluded."""
    out = []
    for i in range(1, n + 1):
        t, q = i / n, list(pts)
        while len(q) > 1:
            q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(q, q[1:])]
        out.append(q[0])
    return out


def _arc(p0, rx, ry, phi, large, sweep, p1, n=STEPS):
    """SVG elliptical arc to polyline (SVG 1.1 implementation notes, F.6.5), start point excluded."""
    if rx == 0 or ry == 0 or p0 == p1:
        return [p1]
    rx, ry, phi = abs(rx), abs(ry), math.radians(phi)
    c, s = math.cos(phi), math.sin(phi)
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = c * dx + s * dy, -s * dx + c * dy
    lam = (x1 / rx) ** 2 + (y1 / ry) ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    k = math.sqrt(max(0.0, num / (rx * rx * y1 * y1 + ry * ry * x1 * x1)))
    k = -k if large == sweep else k
    cx1, cy1 = k * rx * y1 / ry, -k * ry * x1 / rx
    cx = c * cx1 - s * cy1 + (p0[0] + p1[0]) / 2
    cy = s * cx1 + c * cy1 + (p0[1] + p1[1]) / 2
    a0 = math.atan2((y1 - cy1) / ry, (x1 - cx1) / rx)
    a1 = math.atan2((-y1 - cy1) / ry, (-x1 - cx1) / rx)
    da = a1 - a0
    if sweep and da < 0:
        da += 2 * math.pi
    if not sweep and da > 0:
        da -= 2 * math.pi
    out = []
    for i in range(1, n + 1):
        a = a0 + da * i / n
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        out.append((c * ex - s * ey + cx, s * ex + c * ey + cy))
    out[-1] = p1
    return out


def subpaths(d):
    """Flattened subpaths of one SVG path: list of (points, closed)."""
    toks, i, cmd = TOKEN.findall(d), 0, None
    cur = start = (0.0, 0.0)
    ctrl, out, pts, closed = None, [], [], False

    def flush():
        if len(pts) > 1:
            out.append((pts, closed))

    while i < len(toks):
        if toks[i].isalpha():
            cmd, i = toks[i], i + 1
        elif cmd is None:
            raise ValueError(f'path data starts with a number: {d[:40]}')
        up, rel = cmd.upper(), cmd.islower()
        if up == 'Z':
            closed, cur, ctrl = True, start, None
            flush()
            pts, closed = [], False
            cmd = None
            continue
        a = [float(t) for t in toks[i:i + ARGS[up]]]
        i += ARGS[up]
        ox, oy = cur if rel else (0.0, 0.0)
        if up == 'M':
            flush()
            cur = start = (a[0] + ox, a[1] + oy)
            pts, closed, ctrl = [cur], False, None
            cmd = 'l' if rel else 'L'      # further pairs after M are line-tos
            continue
        if up in 'LHV':
            nxt = {'L': lambda: (a[0] + ox, a[1] + oy), 'H': lambda: (a[0] + ox, cur[1]),
                   'V': lambda: (cur[0], a[0] + oy)}[up]()
            pts.append(nxt)
            cur, ctrl = nxt, None
        elif up in 'CS':
            c1 = (a[0] + ox, a[1] + oy) if up == 'C' else (
                (2 * cur[0] - ctrl[0], 2 * cur[1] - ctrl[1]) if ctrl else cur)
            rest = a[2:] if up == 'C' else a
            c2, end = (rest[0] + ox, rest[1] + oy), (rest[2] + ox, rest[3] + oy)
            pts += _bezier([cur, c1, c2, end])
            cur, ctrl = end, c2
        elif up in 'QT':
            c1 = (a[0] + ox, a[1] + oy) if up == 'Q' else (
                (2 * cur[0] - ctrl[0], 2 * cur[1] - ctrl[1]) if ctrl else cur)
            end = (a[2] + ox, a[3] + oy) if up == 'Q' else (a[0] + ox, a[1] + oy)
            pts += _bezier([cur, c1, end])
            cur, ctrl = end, c1
        else:   # A
            end = (a[5] + ox, a[6] + oy)
            pts += _arc(cur, a[0], a[1], a[2], int(a[3]), int(a[4]), end)
            cur, ctrl = end, None
    flush()
    return [(p, c or math.dist(p[0], p[-1]) < CLOSE) for p, c in out]


def layers(svg):
    """{layer name: [(points, closed), ...]} for one SVG file; the layer comes from the group's stroke."""
    out = {}
    for g in ET.parse(svg).getroot().iter(NS + 'g'):
        name = LAYER[g.get('stroke', '').lower()]
        for p in g.iter(NS + 'path'):
            out.setdefault(name, []).extend(subpaths(p.get('d')))
    return out


def materials():
    """{part name: material}, from the per-sheet files the parts are laid out on."""
    out = {}
    for sheet in sorted((ROOT / '판별_시트').glob('*.svg')):
        mat = MATERIAL[sheet.stem.split('_')[0]]
        for g in ET.parse(sheet).getroot().iter(NS + 'g'):
            if g.get('id', '').endswith('-cut'):
                out[g.get('id')[:-4]] = mat
    return out


def part(svg, material):
    """One part: outer outline, closed inner cut-outs (holes), the polygon of both, open cuts (kerf slits),
    optional-layer shapes and label strokes, all in the part's drawn mm."""
    lay = layers(svg)
    closed = [p for p, c in lay.get('cut', []) if c and len(p) > 2]
    outline = max(closed, key=lambda p: abs(Polygon(p).area))
    holes = [p for p in closed if p is not outline]
    poly = Polygon(outline, holes).buffer(0)
    return {
        'name': Path(svg).stem,
        'material': material,
        'outline': outline,
        'poly': poly,
        'holes': holes,
        'open_cuts': [p for p, c in lay.get('cut', []) if not c],
        'optional': [p for p, _ in lay.get('optional', [])],
        'label': [p for p, _ in lay.get('label', [])],
        'engrave': [p for p, _ in lay.get('engrave', [])],
    }


def parts():
    """Every part in 부품_낱개, keyed by name."""
    mats = materials()
    return {f.stem: part(f, mats[f.stem]) for f in sorted((ROOT / '부품_낱개').glob('*.svg'))}


def hole_info(pts):
    """Centre, bounding size and an equivalent-circle diameter of one closed cut-out."""
    p = Polygon(pts)
    x0, y0, x1, y1 = p.bounds
    return {'c': (round(p.centroid.x, 2), round(p.centroid.y, 2)), 'w': round(x1 - x0, 2), 'h': round(y1 - y0, 2),
            'dia': round(2 * math.sqrt(p.area / math.pi), 2)}


def _spans(poly, x):
    """Material spans (y0, y1) where the vertical line at x crosses the part."""
    x0, y0, x1, y1 = poly.bounds
    g = poly.intersection(LineString([(x, y0 - 1), (x, y1 + 1)]))
    return sorted((s.bounds[1], s.bounds[3]) for s in getattr(g, 'geoms', [g]) if not s.is_empty)


def slots(p, edge, width=(2.4, 3.6), dip=1.5, step=0.05):
    """Slots of material thickness cut into the top or bottom edge of a part, as drawn (y down).
    Each is {'x': centre, 'w': width, 'end': y of its closed end}. Found by scanning vertical lines: a slot
    is a run between a step inward (deeper than dip) and the next step back out, of the given width."""
    poly = p['poly']
    x0, _, x1, _ = poly.bounds
    xs = [x0 + step * i for i in range(1, int((x1 - x0) / step))]
    sign = 1 if edge == 'top' else -1          # depth from the edge, so one rule serves both edges
    depth = []
    for x in xs:
        sp = _spans(poly, x)
        depth.append(sign * (sp[0][0] if edge == 'top' else sp[-1][1]) if sp else float('-inf'))
    steps_in = [k for k in range(1, len(xs)) if depth[k] - depth[k - 1] > dip]
    out, last = [], 0
    for k in steps_in:
        if k < last:
            continue
        m = next((m for m in range(k + 1, len(xs)) if depth[m - 1] - depth[m] > dip), None)
        if m is None or not width[0] <= xs[m] - xs[k] <= width[1]:
            continue
        last = m
        inner = sorted(depth[k:m])[(m - k) // 2]
        out.append({'x': round((xs[k] + xs[m - 1]) / 2, 2), 'w': round(xs[m] - xs[k], 2), 'end': round(sign * inner, 2)})
    return out
