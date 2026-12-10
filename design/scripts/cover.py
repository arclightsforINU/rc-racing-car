# Body (cover) v5 for the page's 3D view: every laser-cut part of inputs/cover_v5/부품_낱개 placed in the
# car frame of docs/RC-car-body-brief.md (G mm rearward, Y mm to the left, H mm above the ground).
# Usage: cover.py OUT.json
#
# Output: {panels, skins}. outline and holes are in the part's own mm as drawn (SVG x right, y down).
# - panels: the flat parts {id, material, outline, holes, o, u, v}; a drawn point (x, y) sits at
#   o + x*u + y*v. o lies on the panel's mid-plane, so a renderer extrudes half the material thickness to
#   each side.
# - skins: each kerf-bent skin as strips between its kerf rows (ids like K5L#3) {id, material, outline,
#   holes, at, holesAt}. A strip is not flat: at / holesAt give, for each drawn vertex, its point on the
#   skin's mid-surface in the car frame, so a renderer triangulates the drawn rings and places the
#   vertices at those points.
#
# The assembly is read from the joints, not typed in:
# - Side panels PL1+PL2 / PR1+PR2: wheel arches over the axles (brief: G 72 and 336, wheel dia 70), which
#   fixes G, and RAISE above concentric, which fixes the height of the bottom edge. Y from the ribs' leg slots.
# - Ribs R2-R8 and the rear face RP: halving joints with the side panels' top slots, front to back.
# - Spines SL1+SL2 / SR1+SR2: their bottom notches on the ribs' top notches. The two front notches of
#   SL1/SR1 hold the front face FP and the small hood former R1.
# - Skins K1-K9: one per bay between transverse parts, front to back; each is centred on the car's
#   centre line and wraps the outer edges of the two parts bounding its bay. K5 and K6 are each cut in
#   two (L, R) and joined on the left spine.
# - The 2 mm acrylic LCDW covers the LCD window of K5R from outside.
# Emblems E1-E3 have no placement in the files and the TEST piece is not part of the body; both are left
# out.
import json
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box

from svgparts import hole_info, parts, slots

AXLES = (72, 336)           # brief: axle G
WHEEL_R = 35                # brief: wheel dia 70
RAISE = 7                   # mm the arch centres sit above the axles: the rear sonar holder on its shelf needs it under the roof (parts.py)
FACET = 8                   # mm: kerf rows closer than this fold into one flat facet
FRONT_ROW = ('PL1', 'PR1')  # side panel pieces; the arch of each fixes its G
REAR_ROW = ('PL2', 'PR2')
RIBS = (('R2', 'R3', 'R4'), ('R5', 'R6', 'R7', 'R8', 'RP'))   # in the front / rear side panels' slots
SPINES = {'SL1': 1, 'SL2': 1, 'SR1': -1, 'SR2': -1}          # side of the car (+1 = left)
SPINE_FRONT = ('FP', 'R1')  # parts in the front spines' notches ahead of R2, front to back
BAYS = ('FP', 'R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'RP')
SKINS = (('K1',), ('K2',), ('K3',), ('K4',), ('K5L', 'K5R'), ('K6L', 'K6R'), ('K7',), ('K8',), ('K9',))
WIDTH_TOL = 0.15            # see Body.skin_map
BRIDGE = 2.5                # mm: half the widest edge notch a skin spans without following it
SPINE_SEAT = 15             # mm: rib top notches deeper than this below the rib top hold other things
THICK = {'acrylic3': 3, 'mdf3': 3, 'acrylic2': 2}
EX, EY, EZ = np.eye(3)


class Body:
    def __init__(self):
        self.P = parts()
        # The optional layer is the wiper wire slot in K5R. Stage 1 uses the wiper, so it is cut.
        for p in self.P.values():
            for q in p['optional']:
                if len(q) > 2:
                    p['poly'] = p['poly'].difference(Polygon(q))
        self.at = {}        # part name -> (o, u, v)
        self.member = {}    # transverse part name -> (G, cx, oH): drawn (x, y) at (G, x - cx, oH - y)

    # ---- frame parts ---------------------------------------------------------------------------
    def bottom(self, name):
        return self.P[name]['poly'].bounds[3]

    def arch_centre(self, name):
        """Least-squares circle through the wheel arch (outline points well inside the arch span)."""
        o = np.array(self.P[name]['outline'])
        bot = self.bottom(name)
        lo = o[(o[:, 1] < bot - 3)]
        # the arch spans the widest stretch of the bottom line that has no material just above it
        poly = self.P[name]['poly']
        xs = np.sort(o[np.abs(o[:, 1] - bot) < .2][:, 0])
        open_ = [(a, b) for a, b in zip(xs, xs[1:]) if not poly.contains(Point((a + b) / 2, bot - 1))]
        x0, x1 = max(open_, key=lambda ab: ab[1] - ab[0])
        pts = lo[(lo[:, 0] > x0 + 2) & (lo[:, 0] < x1 - 2) & (lo[:, 1] > bot - 60)]
        for _ in range(5):      # drop the steps and slits at the arch's feet, which are off the circle
            A = np.c_[2 * pts, np.ones(len(pts))]
            cx, cy, c = np.linalg.lstsq(A, (pts ** 2).sum(1), rcond=None)[0]
            r = np.sqrt(c + cx * cx + cy * cy)
            err = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r)
            pts = pts[err < max(1.0, 2 * np.median(err))]
        return cx, bot - cy, r

    def place_side_panels(self):
        arches = {n: self.arch_centre(n) for n in FRONT_ROW + REAR_ROW}
        self.base = WHEEL_R + RAISE - np.mean([a[1] for a in arches.values()])   # H of the bottom edge
        spans = [(max(ss) - min(ss)) / 2 for ss in
                 ([s['x'] for s in slots(self.P[r], 'bottom')] for r in RIBS[0] + RIBS[1][:-1])]
        self.half = float(np.mean(spans))                                   # Y of the side panels
        self.gx = {}
        for row, axle in ((FRONT_ROW, AXLES[0]), (REAR_ROW, AXLES[1])):
            for n in row:
                self.gx[n] = axle - arches[n][0]
                side = 1 if n.startswith('PL') else -1
                self.at[n] = (np.array([self.gx[n], side * self.half, self.base + self.bottom(n)]), EX, -EZ)
        self.arches = arches

    def panel_h(self, name, y):
        return self.base + self.bottom(name) - y

    def place_ribs(self):
        """Each rib sits in the side panels' top slots, front to back; the rib's leg slot end meets the
        panel slot end. Left (PL) and right (PR) estimates are averaged."""
        for panels, row in zip((FRONT_ROW, REAR_ROW), RIBS):
            est = {}
            for n in panels:
                side = 1 if n.startswith('PL') else -1
                for r, s in zip(row, slots(self.P[n], 'top')):
                    legs = slots(self.P[r], 'bottom')
                    cx = (legs[0]['x'] + legs[-1]['x']) / 2
                    leg = max(legs, key=lambda t: side * t['x'])      # drawn x - cx = Y
                    est.setdefault(r, []).append((s['x'] + self.gx[n], cx, self.panel_h(n, s['end']) + leg['end']))
            for r, e in est.items():
                self.member[r] = tuple(np.mean(e, axis=0))

    def notch_h(self, r, side):
        """H of the closed end of rib r's top notch on one side (the other side's if not found)."""
        g, cx, oh = self.member[r]
        top = self.P[r]['poly'].bounds[1]
        ns = [t for t in slots(self.P[r], 'top') if t['end'] < top + SPINE_SEAT]
        n = max(ns, key=lambda t: side * (t['x'] - cx))
        return n['x'] - cx, oh - n['end']

    def place_spines(self):
        """Spines: G offset from their bottom notches on the ribs' top notches; H from the notch ends."""
        rib_g = {r: self.member[r][0] for r in RIBS[0] + RIBS[1][:-1]}
        self.spine = {}
        for n, side in SPINES.items():
            ns = slots(self.P[n], 'bottom')
            # offset that lands the most notches on rib planes (within 2 mm), then refined on those
            offs = [g - s['x'] for s in ns for g in rib_g.values()]
            best = max(offs, key=lambda d: sum(min(abs(s['x'] + d - g) for g in rib_g.values()) < 2 for s in ns))
            match = [(s, min(rib_g, key=lambda r: abs(s['x'] + best - rib_g[r]))) for s in ns]
            match = [(s, r) for s, r in match if abs(s['x'] + best - rib_g[r]) < 2]
            gx = float(np.mean([rib_g[r] - s['x'] for s, r in match]))
            hy = [self.notch_h(r, side) for _, r in match]
            oh = float(np.mean([h + s['end'] for (s, _), (_, h) in zip(match, hy)]))
            y = float(np.mean([abs(yy) for yy, _ in hy])) * side
            self.at[n] = (np.array([gx, y, oh]), EX, -EZ)
            self.spine[n] = (gx, y, oh, [s for s in ns if s not in [m for m, _ in match]])

    def place_front(self):
        """FP and R1 sit in the front spines' two leading notches (FP first): their top slot ends meet."""
        est = {}
        for n in ('SL1', 'SR1'):
            gx, y, oh, free = self.spine[n]
            for name, s in zip(SPINE_FRONT, sorted(free, key=lambda t: t['x'])):
                tops = slots(self.P[name], 'top')
                cx = (tops[0]['x'] + tops[-1]['x']) / 2
                est.setdefault(name, []).append((s['x'] + gx, cx, oh - s['end'] + tops[0]['end']))
        for name, e in est.items():
            self.member[name] = tuple(np.mean(e, axis=0))

    def members_to_at(self):
        # transverse parts are drawn as seen from the front: drawn x grows to the car's left (+Y). RP's
        # two leg slots differ in depth and only fit PL2 / PR2 this way round; the others are symmetric.
        for r, (g, cx, oh) in self.member.items():
            self.at[r] = (np.array([g, -cx, oh]), EY, -EZ)

    # ---- skins -----------------------------------------------------------------------------------
    def outer_path(self, name):
        """Outer edge of a transverse part in (Y, H), from its lowest outer-left point over the top to
        its lowest outer-right point, with the arc length from the centre line (positive to the left)."""
        g, cx, oh = self.member[name]
        # a skin bridges the narrow slots and notches in the edge it lies on: close them first
        closed = self.P[name]['poly'].buffer(BRIDGE, join_style=2).buffer(-BRIDGE, join_style=2)
        o = np.array(closed.exterior.coords[:-1])
        p = np.c_[o[:, 0] - cx, oh - o[:, 1]]
        n = len(p)
        i_l = int(np.argmax(p[:, 0] - .05 * p[:, 1]))
        i_r = int(np.argmin(p[:, 0] + .05 * p[:, 1]))
        top = int(np.argmax(p[:, 1] - 1e-3 * np.abs(p[:, 0])))
        for d in (1, -1):
            idx, k = [i_r], i_r
            while k != i_l:
                k = (k + d) % n
                idx.append(k)
            if top in idx:
                break
        path = p[idx]                                          # right (-Y) to left (+Y)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
        crest = np.flatnonzero((path[:, 1] > path[:, 1].max() - 30)[:-1] & (path[:-1, 0] <= 0) & (path[1:, 0] > 0))
        k = crest[0]
        mid = np.interp(0, path[k:k + 2, 0], s[k:k + 2])
        return g, path, s - mid

    @staticmethod
    def along(path, s, at):
        """Point at signed arc length `at` on a path, continuing straight past its ends."""
        if at <= s[0]:
            d = path[1] - path[0]
            return path[0] + d / np.linalg.norm(d) * (at - s[0])
        if at >= s[-1]:
            d = path[-1] - path[-2]
            return path[-1] + d / np.linalg.norm(d) * (at - s[-1])
        return np.array([np.interp(at, s, path[:, 0]), np.interp(at, s, path[:, 1])])

    def skin_centre(self, names):
        """For each piece of one skin: the y of the car's centre line on its front and rear edges. Each
        edge wraps the profile of one transverse part, so it is centred on its own length. A split pair
        (L, R) is joined on L's first row and R's last row (the seam) before centring."""
        span = {n: edge_spans(self.P[n]['poly']) for n in names}
        if len(names) == 1:
            return {names[0]: tuple(sum(e) / 2 for e in span[names[0]])}
        left, right = names
        yl, yr = self.P[left]['poly'].bounds[1], self.P[right]['poly'].bounds[3]
        half = [((r1 - r0) - (l1 - l0)) / 2 for (l0, l1), (r0, r1) in zip(span[left], span[right])]
        return {left: tuple(yl - h for h in half), right: tuple(yr - h for h in half)}

    def skin_map(self, name, centre, front, rear):
        """Drawn (x, y) of a skin -> the point of its inner face in the car frame, and the span of drawn
        rows (y0, y1) the map holds for. Each drawn row runs straight from the front part's outer edge to
        the rear part's, at the same arc length from the centre line on both. The span ends where either
        edge leaves its part: past that, a skin's end hangs free (the flaps that wrap the nose and tail
        corners) and its shape is not fixed by the parts."""
        ga, pa, sa = self.outer_path(front)
        gb, pb, sb = self.outer_path(rear)
        front_edge, rear_edge = side_edges(self.P[name]['poly'])
        lo = max(front_edge[0, 1], rear_edge[0, 1], sa[0] + centre[0], sb[0] + centre[1])
        hi = min(front_edge[-1, 1], rear_edge[-1, 1], sa[-1] + centre[0], sb[-1] + centre[1])
        # a flap also shows as rows much wider than the bay: keep the central run of rows whose width is
        # within WIDTH_TOL of the skin's middle row
        ys = np.arange(lo, hi, .5)
        w = np.array([edge_x(rear_edge, y) - edge_x(front_edge, y) for y in ys])
        ok = np.abs(w - w[len(w) // 2]) <= WIDTH_TOL * w[len(w) // 2]
        mid = len(ys) // 2
        a = mid - np.argmin(ok[mid::-1]) + 1 if not ok[:mid + 1].all() else 0
        b = mid + np.argmin(ok[mid:]) - 1 if not ok[mid:].all() else len(ys) - 1
        span = (ys[a], ys[b])

        def to3d(x, y):
            xf, xr = edge_x(front_edge, y), edge_x(rear_edge, y)
            f = (x - xf) / (xr - xf)
            a = self.along(pa, sa, y - centre[0])
            b = self.along(pb, sb, y - centre[1])
            return np.array([ga + f * (gb - ga), a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])])
        return to3d, span

    def skin_strips(self, name, to3d, span):
        """The part of a skin within span, as strips between its kerf rows (rows closer than FACET
        joined), every vertex placed by to3d and moved out by half the material onto the mid-surface.
        Also returns the skin's worst edge error: the largest change in mm of an outline edge's length
        from the drawing to the car, which stays small only if the skin really fits its two parts."""
        p = self.P[name]
        half = THICK[p['material']] / 2
        bx0, _, bx1, _ = p['poly'].bounds
        poly = p['poly'].intersection(box(bx0 - 1, span[0], bx1 + 1, span[1]))
        x0, y0, x1, y1 = poly.bounds
        rows = sorted(np.mean(np.array(c)[:, 1]) for c in p['open_cuts'])
        cuts = [y0]
        for k, r in enumerate(rows):
            first_or_last = k == 0 or k == len(rows) - 1
            if r - cuts[-1] >= FACET or (first_or_last and r - cuts[-1] > 1):
                cuts.append(r)
        if y1 - cuts[-1] < FACET / 2 and len(cuts) > 1:
            cuts.pop()
        cuts.append(y1)
        out, worst = [], 0.0
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            piece = poly.intersection(box(x0 - 1, a, x1 + 1, b))
            pieces = [f for f in getattr(piece, 'geoms', [piece]) if f.geom_type == 'Polygon' and f.area >= 1]
            for j, f in enumerate(pieces):
                rings = [np.array(f.exterior.coords[:-1])] + [np.array(h.coords[:-1]) for h in f.interiors]
                inner = [np.array([to3d(x, y) for x, y in r]) for r in rings]
                _, u, v, _ = rigid(rings[0], inner[0])
                lift = self.outward(u, v, inner[0].mean(0)) * half
                for r2, r3 in zip(rings, inner):
                    l2 = np.hypot(*np.diff(np.vstack([r2, r2[:1]]), axis=0).T)
                    l3 = np.linalg.norm(np.diff(np.vstack([r3, r3[:1]]), axis=0), axis=1)
                    worst = max(worst, float(np.max(np.abs(l3 - l2))))
                fid = f'{name}#{k + 1}' + (f'.{j + 1}' if len(pieces) > 1 else '')
                out.append(strip(fid, p['material'], rings, [r + lift for r in inner]))
        return out, worst

    # ---- output -----------------------------------------------------------------------------------
    def build(self):
        self.place_side_panels()
        self.place_ribs()
        self.place_spines()
        self.place_front()
        self.members_to_at()
        panels = [entry(n, self.P[n]['material'], self.P[n]['poly'], *self.at[n]) for n in sorted(self.at)]
        skins, self.fit, self.maps, self.left_out = [], {}, {}, {}
        for names, front, rear in zip(SKINS, BAYS, BAYS[1:]):
            centres = self.skin_centre(names)
            for n in names:
                self.maps[n], span = self.skin_map(n, centres[n], front, rear)
                strips, self.fit[n] = self.skin_strips(n, self.maps[n], span)
                self.left_out[n] = self.P[n]['poly'].area - sum(Polygon(s['outline'], s['holes']).area for s in strips)
                skins += strips
        panels.append(self.window_cover())
        return {'panels': panels, 'skins': skins}

    def marks(self):
        """Car-frame spots of the body features the rest of the page places things against: the bottom
        edge, the side panels, the lamp and sonar holes of the two faces (inner face G), the rear face's
        opening, the LCD window, the light-sensor hole and the wiper slot (points on the skin's inner
        face, with the outward normal)."""
        rnd = lambda q, k=1: [round(float(t), k) for t in q]

        def face(name):
            o, u, v = self.at[name]
            inside = 1 if o[0] < np.mean(AXLES) else -1
            holes = []
            for h in self.P[name]['holes']:
                c, d = Polygon(h).centroid, hole_info(h)['dia']
                q = o + c.x * u + c.y * v
                holes.append(rnd([q[1], q[2], d]))
            return {'g': round(float(o[0] + inside * THICK[self.P[name]['material']] / 2), 1),
                    'inside': inside, 'holes': sorted(holes)}

        def on_skin(name, x, y):
            f = self.maps[name]
            at = f(x, y)
            u, v = f(x + 1, y) - at, f(x, y + 1) - at
            n = np.cross(u, v)
            n = n / np.linalg.norm(n)
            return {'at': rnd(at), 'normal': rnd(np.sign(self.outward(u, v, at) @ n) * n, 3)}

        k5 = self.P['K5R']
        win = max(k5['holes'], key=lambda h: Polygon(h).area)
        wx0, wy0, wx1, wy1 = Polygon(win).bounds
        slot = Polygon(next(q for q in k5['optional'] if len(q) > 2))
        cds = Polygon(self.P['K6R']['holes'][0])
        g, cx, oh = self.member['RP']
        rp = self.P['RP']['poly']
        up = rp.intersection(LineString([(cx, -1e3), (cx, 1e3)]))           # material above the opening
        mid = rp.intersection(LineString([(-1e3, oh - self.base - 40), (1e3, oh - self.base - 40)]))
        gap = max(((a.bounds[2], b.bounds[0]) for a, b in zip(getattr(mid, 'geoms', []), list(getattr(mid, 'geoms', []))[1:])),
                  key=lambda ab: ab[1] - ab[0])
        return {
            'base': round(float(self.base), 2),
            'sideY': round(float(self.half), 2),
            'front': face('FP'),
            'rear': dict(face('RP'), opening={'y': rnd([gap[0] - cx, gap[1] - cx]), 'top': round(float(oh - up.bounds[3]), 1)}),
            'lcdWindow': dict(on_skin('K5R', *Polygon(win).centroid.coords[0]), size=rnd([wx1 - wx0, wy1 - wy0]),
                              corners=[on_skin('K5R', x, y)['at'] for x, y in ((wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1))]),
            'cdsHole': dict(on_skin('K6R', *cds.centroid.coords[0]), dia=round(hole_info(self.P['K6R']['holes'][0])['dia'], 1)),
            'wiperSlot': dict(on_skin('K5R', *slot.centroid.coords[0]), size=rnd(np.array(slot.bounds[2:]) - slot.bounds[:2])),
        }

    def outward(self, u, v, at):
        """Unit normal of the plane (u, v) at point `at`, pointing away from the car's inside."""
        n = np.cross(u, v)
        return n if np.dot(n, at - np.array([at[0], 0, self.base + 40])) > 0 else -n

    def window_cover(self):
        """LCDW: flat on the outside of K5R, centred on the window and lying along the skin there."""
        k = self.P['K5R']
        win = max((Polygon(h) for h in k['holes']), key=lambda q: q.area)
        c = np.array(win.centroid.coords[0])
        f = self.maps['K5R']
        at = f(*c)
        u = f(*(c + (1, 0))) - at
        u /= np.linalg.norm(u)
        v = f(*(c + (0, 1))) - at
        v -= (v @ u) * u
        v /= np.linalg.norm(v)
        w = self.P['LCDW']
        wx0, wy0, wx1, wy1 = w['poly'].bounds
        wc = np.array([(wx0 + wx1) / 2, (wy0 + wy1) / 2])
        centre3 = at + self.outward(u, v, at) * (THICK[k['material']] + THICK[w['material']] / 2)
        return entry('LCDW', w['material'], w['poly'], centre3 - wc[0] * u - wc[1] * v, u, v)

def corners(poly, reach=3.0):
    """A skin's four corners: in each quadrant around the centre of its bounding box, the outline point
    that turns most sharply (convex) between the points `reach` mm before and after it."""
    ring = poly.exterior
    if not ring.is_ccw:
        ring = type(ring)(list(ring.coords)[::-1])
    o = np.array(ring.coords[:-1])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(o, axis=0).T))]
    total = ring.length
    at = lambda d: np.array(ring.interpolate(d % total).coords[0])
    turn = []
    for p, d in zip(o, s):
        a, b = p - at(d - reach), at(d + reach) - p
        turn.append(np.arctan2(a[0] * b[1] - a[1] * b[0], a @ b))   # > 0: convex on a counter-clockwise ring
    turn = np.array(turn)
    x0, y0, x1, y1 = poly.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    quads = [(o[:, 0] < cx) & (o[:, 1] < cy), (o[:, 0] < cx) & (o[:, 1] >= cy),
             (o[:, 0] >= cx) & (o[:, 1] < cy), (o[:, 0] >= cx) & (o[:, 1] >= cy)]
    return o, [int(np.flatnonzero(q)[np.argmax(turn[q])]) for q in quads]


def side_edges(poly):
    """Front and rear edges of a skin as outline chains (y ascending): the front edge joins the two
    front corners without passing the rear ones."""
    o, idx = corners(poly)
    n = len(o)

    def chain(i, j, avoid):
        for d in (1, -1):
            run, k = [i], i
            while k != j:
                k = (k + d) % n
                run.append(k)
            if not set(avoid) & set(run):
                c = o[run]
                return c[np.argsort(c[:, 1], kind='stable')]
    return chain(idx[0], idx[1], idx[2:]), chain(idx[2], idx[3], idx[:2])


def edge_spans(poly):
    """(y first, y last) of a skin's front edge and of its rear edge."""
    return [(c[0, 1], c[-1, 1]) for c in side_edges(poly)]


def edge_x(c, y):
    return float(np.interp(y, c[:, 1], c[:, 0]))


def rigid(p2, p3):
    """Rigid map of 2D points onto 3D points (least squares): returns o, u, v and the worst miss."""
    a, b = p2.mean(0), p3.mean(0)
    m = (p3 - b).T @ (p2 - a)
    uu, _, vt = np.linalg.svd(m, full_matrices=False)
    r = uu @ vt
    o = b - r @ a
    res = np.linalg.norm(p2 @ r.T + o - p3, axis=1).max()
    return o, r[:, 0], r[:, 1], float(res)


def strip(pid, material, rings, rings3):
    flat = lambda r: [[round(float(x), 1), round(float(y), 1)] for x, y in r]
    space = lambda r: [[round(float(t), 1) for t in q] for q in r]
    return {'id': pid, 'material': material, 'outline': flat(rings[0]), 'holes': [flat(r) for r in rings[1:]],
            'at': space(rings3[0]), 'holesAt': [space(r) for r in rings3[1:]]}


def entry(pid, material, poly, o, u, v):
    rnd = lambda q, k: [round(float(t), k) for t in q]
    return {'id': pid, 'material': material,
            'outline': [[round(x, 1), round(y, 1)] for x, y in poly.exterior.coords[:-1]],
            'holes': [[[round(x, 1), round(y, 1)] for x, y in h.coords[:-1]] for h in poly.interiors],
            'o': rnd(o, 2), 'u': rnd(u, 4), 'v': rnd(v, 4)}


def main():
    body = Body()
    out = body.build()
    out['marks'] = body.marks()
    with open(sys.argv[1], 'w') as f:
        json.dump(out, f, separators=(',', ':'))


if __name__ == '__main__':
    main()
