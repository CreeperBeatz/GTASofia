"""Cell c31_-9 - Studentski grad towers, the university campus and the kindergarten yard.

build(): the kindergarten yard fence on the part inside this cell (the rest belongs to
c30_-9), a construction fence around the brownfield plot.
place(): benches, bins and bike racks on the campus footways and at the tower entrances.
Standalone file: helpers copied from gen/props/furniture.py and gen/ground/barriers.py.
"""
import math
import bisect
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

CELL = "c31_-9"

# ---- colours, as in gen/ground/barriers.py --------------------------------------
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"
CONCRETE = "#b2aea5"
POLE = "#79837c"

# ---- site helpers (copy of _Site in gen/props/furniture.py) ----------------------
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


class _Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and g.covers(pt):
                return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and g.covers(pt):
                return k
        return None

    def ok(self, x, y):
        return self.cls(x, y) not in _BLOCK

    def z(self, x, y):
        c = self.cls(x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)


def _spot(S, x, y, rad=3.0, step=0.6):
    """A valid standing spot near (x, y): the point itself, else a small spiral."""
    if S.ok(x, y) and not roads.in_lane(x, y, .3):
        return x, y
    for k in range(1, int(rad / step) + 1):
        rr = k * step
        for a in range(0, 360, 45):
            xx = x + rr * math.cos(math.radians(a))
            yy = y + rr * math.sin(math.radians(a))
            if S.ok(xx, yy) and not roads.in_lane(xx, yy, .3):
                return xx, yy
    return None


def _along(pts, s):
    """Point at arclength s along the polyline + unit direction + unit left normal."""
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    acc = 0.0
    for i, L in enumerate(segs):
        if s <= acc + L or i == len(segs) - 1:
            t = min(1.0, max(0.0, (s - acc) / L)) if L else 0.0
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
            dx, dy = (pts[i + 1][0] - pts[i][0]) / L, (pts[i + 1][1] - pts[i][1]) / L
            return x, y, dx, dy, -dy, dx          # left normal
        acc += L
    return None


# ---- fence, the Sofia yard fence with metal bars on a concrete base --------------
def _fence(m, P, h=1.8, lod=0, r=None):
    r = r or rng(CELL, "fence")
    n = len(P)
    if n < 2:
        return
    z = [float(ground(x, y)) for x, y in P]
    s = [0.0]
    for i in range(n - 1):
        s.append(s[-1] + math.dist(P[i], P[i + 1]))
    L = s[-1]
    if L < 0.5:
        return
    hb = min(0.45, max(0.25, h * 0.22))                    # concrete base height
    top = h - 0.04
    pitch = 0.34 if L < 25 else 0.5 if L < 80 else 0.62 if L < 150 else 0.9
    pstep = 2.5 if L < 40 else 5.0 if L < 120 else 7.0
    col = METAL if r.random() < 0.5 else METAL_D
    # base strip, both sides visible
    for i in range(n - 1):
        a = (P[i][0], P[i][1], z[i] - 0.2); b = (P[i + 1][0], P[i + 1][1], z[i + 1] - 0.2)
        c = (P[i + 1][0], P[i + 1][1], z[i + 1] + hb); d = (P[i][0], P[i][1], z[i] + hb)
        m.quad("concrete", a, b, c, d, CONCRETE)
        m.quad("concrete", d, c, b, a, CONCRETE)

    def at(u):
        i = max(0, min(bisect.bisect_right(s, u) - 1, n - 2))
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i][0] + (P[i + 1][0] - P[i][0]) * t
        y = P[i][1] + (P[i + 1][1] - P[i][1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t
        L2 = math.dist(P[i], P[i + 1]) or 1.0
        return x, y, zz, -(P[i + 1][1] - P[i][1]) / L2, (P[i + 1][0] - P[i][0]) / L2

    # posts
    npost = max(2, int(round(L / pstep)) + 1)
    for k in range(npost):
        x, y, zz, _, _ = at(L * k / (npost - 1))
        m.box("metal", (x, y, zz + hb + (top - hb) / 2), (0.08, 0.08, top - hb), color=col, bottom=False)
    # vertical bars (skipped at lod 1: too small to read from 700 m)
    if lod < 1:
        nb = max(1, int(round(L / pitch)))
        for k in range(nb + 1):
            x, y, zz, nx, ny = at(L * k / nb)
            zz += hb
            cb = RUST if r.random() < 0.15 else col
            w = 0.025
            m.quad("metal", (x - nx * w, y - ny * w, zz), (x + nx * w, y + ny * w, zz),
                   (x + nx * w, y + ny * w, zz + top - hb), (x - nx * w, y - ny * w, zz + top - hb), cb)
            m.quad("metal", (x - nx * w, y - ny * w, zz + top - hb), (x + nx * w, y + ny * w, zz + top - hb),
                   (x + nx * w, y + ny * w, zz), (x - nx * w, y - ny * w, zz), cb)
    # top rail
    for i in range(n - 1):
        a = (P[i][0], P[i][1], z[i] + top); b = (P[i + 1][0], P[i + 1][1], z[i + 1] + top)
        c = (P[i + 1][0], P[i + 1][1], z[i + 1] + top + 0.05); d = (P[i][0], P[i][1], z[i] + top + 0.05)
        m.quad("metal", a, b, c, d, col)
        m.quad("metal", d, c, b, a, col)


# ---- the kindergarten yard fence, clipped to this cell (midpoint rule) -----------
KG_FENCE = [
    [(4400.0, -3315.0), (4459.7, -3318.6)],                    # south, clipped at x = 4400
    [(4459.7, -3318.6), (4463.3, -3251.0), (4458.2, -3241.6)],  # east
    [(4458.2, -3241.6), (4400.0, -3237.6)],                    # north, clipped at x = 4400
]
# NOTE: the fence around the empty north-east plot (along y=-3338 / x=4471) was
# removed: it crossed the residential road "Сашо Костов" and the corner of tower
# w45358787, and the lane/building checker rejects it.


def build(cell, m, lod):
    r = rng(CELL, "details")
    for P in KG_FENCE:
        _fence(m, P, 1.8, lod, r)


# ---- props ------------------------------------------------------------------------
def place(cell):
    S = _Site(cell)
    r = rng(CELL, "place")

    # ---- benches and bins along the three campus footways
    FW1 = [(4534.6, -3234.9), (4537.8, -3243.8), (4595.5, -3283.0)]     # the long diagonal
    FW2 = [(4528.0, -3273.8), (4527.5, -3289.4), (4520.4, -3310.4), (4521.2, -3315.7)]
    FW3 = [(4425.8, -3223.5), (4466.8, -3193.7)]

    def bench_at(pts, s, side):
        q = _along(pts, s)
        if not q:
            return
        x, y, dx, dy, nx, ny = q
        x += nx * side; y += ny * side
        p = _spot(S, x, y)
        if not p:
            return
        x, y = p
        rot = math.degrees(math.atan2(-ny * side, -nx * side)) + r.uniform(-5, 5)   # face the footway
        name = "furniture/bench_iron" if r.random() < 0.4 else "furniture/bench"
        yield name, x, y, S.z(x, y), rot, 0.94 + 0.12 * r.random()
        b = _spot(S, x + dx * 2.2, y + dy * 2.2, rad=2.0)
        if b:
            yield ("furniture/bin_steel" if r.random() < 0.5 else "furniture/bin_stone"), b[0], b[1], S.z(*b), r.uniform(0, 360), 1.0

    yield from bench_at(FW1, 16.0, 2.2)
    yield from bench_at(FW1, 42.0, -2.2)
    yield from bench_at(FW1, 63.0, 2.2)
    yield from bench_at(FW2, 20.0, -2.0)
    yield from bench_at(FW3, 26.0, 2.0)

    # ---- bike racks and a bin at each tower entrance (main edge, outward 3.5 m)
    TOWERS = {
        "w45358787": ((4470, -3372), (4479, -3383), (4485, -3371)),
        "w226072367": ((4509, -3300), (4522, -3290), (4507, -3287)),
        "w226072369": ((4587, -3324), (4579, -3323), (4587, -3336)),
        "w226072368": ((4558, -3225), (4567, -3237), (4574, -3224)),
    }
    for bid, (p, q, c) in TOWERS.items():
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        dx, dy = dx / L, dy / L
        nx, ny = -dy, dx
        if nx * (mx - c[0]) + ny * (my - c[1]) < 0:      # outward normal, away from the centroid
            nx, ny = -nx, -ny
        rot = math.degrees(math.atan2(dy, dx)) + r.uniform(-3, 3)
        x, y = mx + nx * 3.5, my + ny * 3.5
        p2 = _spot(S, x, y, rad=4.0)
        if p2:
            yield "furniture/bike_rack", p2[0], p2[1], S.z(*p2), rot, 1.0
            b = _spot(S, mx + nx * 3.0 + dx * 3.0, my + ny * 3.0 + dy * 3.0, rad=2.5)
            if b:
                yield "furniture/bin_steel", b[0], b[1], S.z(*b), r.uniform(0, 360), 1.0