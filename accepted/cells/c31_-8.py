"""Cell c31_-8 - the club street (Illuzion, Eleven Club, Passport), the 1970s dormitory
slabs бл.13/14/15 and the retail row.

build(): the underground-parking entrance at the mapped parking_entrance point
(4450.45, -3109.72): dark hatch, barrier arm, P sign.
place(): benches and bins on the footways, bins by the club entrances, bike racks at
the dormitory entrances.
Standalone file: helpers copied from gen/props/furniture.py.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads
from signs import sign_uv

CELL = "c31_-8"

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
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    acc = 0.0
    for i, L in enumerate(segs):
        if s <= acc + L or i == len(segs) - 1:
            t = min(1.0, max(0.0, (s - acc) / L)) if L else 0.0
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
            dx, dy = (pts[i + 1][0] - pts[i][0]) / L, (pts[i + 1][1] - pts[i][1]) / L
            return x, y, dx, dy, -dy, dx
        acc += L
    return None


# ---- underground parking entrance -------------------------------------------------
def _garage(m, x, y, rot, r=None):
    """Dark hatch cover on the ground, red-white barrier arm, P sign on two posts.
    rot = driving direction (into the entrance). Local frame: +x along rot."""
    r = r or rng(CELL, "garage", round(x, 1), round(y, 1))
    z = float(ground(x, y))
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v, dz=0.0):
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + dz)

    HW, HD = 1.6, 1.3                                   # half width across, half depth along
    # hatch cover: a dark slab, its top 9 cm above the ground surface
    m.box("asphalt", (x, y, z + 0.03), (2 * HD, 2 * HW, 0.12), rot=rot, color="#26262a")
    # barrier: post at one end of the drive, arm across it
    pv = HW + 0.5
    m.box("metal", P(0.2, pv, 0.55), (0.14, 0.14, 1.1), rot=rot, color="#6a6f74")
    m.box("metal", P(0.2, pv, 1.17), (0.22, 0.22, 0.26), rot=rot, color="#6a6f74")
    seg = (2 * pv) / 6.0
    for k in range(6):
        u0 = pv - seg * (k + 0.5)
        col = "#d9d6cc" if k % 2 == 0 else "#b04a3a"
        m.box("metal", P(0.2, u0, 1.05), (0.10, seg, 0.09), rot=rot, color=col)
    # P sign on two posts, facing the oncoming traffic (-x local)
    sv = -(HW + 1.3)
    for s in (-0.22, 0.22):
        m.box("metal", P(-0.3, sv + s, 1.12), (0.05, 0.05, 2.25), rot=rot, color="#79837c", bottom=False)
    m.box("metal", P(-0.26, sv, 1.95), (0.04, 0.62, 0.62), rot=rot, color="#71777b")
    a = P(-0.3, sv + 0.275, 1.675); b = P(-0.3, sv - 0.275, 1.675)
    c = P(-0.3, sv - 0.275, 2.225); d = P(-0.3, sv + 0.275, 2.225)
    m.quad("sign", a, b, c, d, uv=sign_uv("parking_p"))


def build(cell, m, lod):
    r = rng(CELL, "details")
    S = _Site(cell)
    x, y = 4450.45, -3109.72
    p = _spot(S, x, y - 1.0, rad=3.0)                    # a metre towards the street, off the wall
    if p:
        _garage(m, p[0], p[1], 90.0, r)                   # cars drive north into the ramp


# ---- props ------------------------------------------------------------------------
def place(cell):
    S = _Site(cell)
    r = rng(CELL, "place")

    # ---- benches and bins along the footways
    FW1 = [(4473.2, -3122.1), (4537.0, -3138.6)]          # south of the clubs
    FW2 = [(4425.1, -3233.8), (4425.8, -3223.5), (4429.5, -3167.6), (4430.8, -3148.2), (4432.6, -3120.0)]

    def bench_at(pts, s, side):
        q = _along(pts, s)
        if not q:
            return
        x, y, dx, dy, nx, ny = q
        p = _spot(S, x + nx * side, y + ny * side)
        if not p:
            return
        x, y = p
        rot = math.degrees(math.atan2(-ny * side, -nx * side)) + r.uniform(-5, 5)
        name = "furniture/bench_iron" if r.random() < 0.4 else "furniture/bench"
        yield name, x, y, S.z(x, y), rot, 0.94 + 0.12 * r.random()
        b = _spot(S, x + dx * 2.2, y + dy * 2.2, rad=2.0)
        if b:
            yield ("furniture/bin_steel" if r.random() < 0.5 else "furniture/bin_stone"), b[0], b[1], S.z(*b), r.uniform(0, 360), 1.0

    yield from bench_at(FW1, 16.0, 2.2)
    yield from bench_at(FW1, 46.0, 2.2)
    yield from bench_at(FW2, 35.0, 2.0)
    yield from bench_at(FW2, 80.0, -2.0)

    # ---- bins by the club entrances (main edges, outward 3 m)
    CLUBS = [
        ((4560, -3124), (4558, -3146), (4575, -3135)),     # Illuzion, west face
        ((4525, -3115), (4527, -3094), (4513, -3105)),     # Eleven Club, east face
        ((4531, -3088), (4530, -3074), (4522, -3081)),     # Passport / Viral Club
        ((4569, -3109), (4569, -3071), (4572, -3085)),     # Blaże restaurant row
    ]
    for p, q, c in CLUBS:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        if nx * (mx - c[0]) + ny * (my - c[1]) < 0:
            nx, ny = -nx, -ny
        b = _spot(S, mx + nx * 3.0, my + ny * 3.0, rad=3.0)
        if b:
            yield ("furniture/bin_steel" if r.random() < 0.5 else "furniture/bin_stone"), b[0], b[1], S.z(*b), r.uniform(0, 360), 1.0

    # ---- bike racks at the dormitory entrances (main edges, outward 3.5 m)
    DORMS = [
        ((4410, -3165), (4405, -3221), (4417, -3172)),     # бл.15
        ((4427, -3061), (4424, -3109), (4449, -3060)),     # бл.14
        ((4495, -2972), (4492, -3015), (4514, -3022)),     # бл.13
    ]
    for p, q, c in DORMS:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        dx, dy = dx / L, dy / L
        nx, ny = -dy, dx
        if nx * (mx - c[0]) + ny * (my - c[1]) < 0:
            nx, ny = -nx, -ny
        rot = math.degrees(math.atan2(dy, dx)) + r.uniform(-3, 3)
        b = _spot(S, mx + nx * 3.5, my + ny * 3.5, rad=4.0)
        if b:
            yield "furniture/bike_rack", b[0], b[1], S.z(*b), rot, 1.0
            t = _spot(S, mx + nx * 3.0 + dx * 3.0, my + ny * 3.0 + dy * 3.0, rad=2.5)
            if t:
                yield "furniture/bin_steel", t[0], t[1], S.z(*t), r.uniform(0, 360), 1.0