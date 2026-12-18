"""Cell c30_-8 - Фантастико supermarket, the 1980s dormitory slabs and the retail row.

build(): parcel lockers, ATMs and the EasyPay cabinet along the Fantastiko east facade
(the OSM points for them fall inside the building or on the yard; the facade positions
come from the shop POIs on edge 3).
place(): bike racks at the mapped bicycle_parking, benches and bins on the footway.
Standalone file: helpers copied from gen/props/furniture.py.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

CELL = "c30_-8"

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


# ---- Fantastiko east facade: lockers / ATMs / EasyPay ----------------------------
# edge 3 of w65134345 runs (4359, -3065) -> (4363, -3007); "at" = metres along it.
_FX, _FY = 4359.0, -3065.0
_UX, _UY = 0.0688, 0.9976          # along the facade, towards the north end
_NX, _NY = 0.9976, -0.0688         # outward normal (east-south-east)
_ROT = math.degrees(math.atan2(_UY, _UX))     # box local y along the facade

# (at, width, depth, height, material colour, kind)
_CABINETS = [
    (4.02, 0.90, 0.55, 2.00, "#8f9296", "locker"),    # grey parcel locker
    (7.41, 1.30, 0.60, 2.20, "#c8b355", "locker"),    # Еконт, faded yellow
    (25.22, 0.90, 0.50, 1.60, "#4a4e52", "atm"),
    (28.82, 0.55, 0.35, 1.30, "#d8d5cc", "easypay"),
    (34.86, 1.30, 0.60, 2.20, "#a8503f", "locker"),    # Speedy, faded red
    (48.67, 0.90, 0.50, 1.60, "#4a4e52", "atm"),
]


def build(cell, m, lod):
    r = rng(CELL, "facade")
    for at, w, d, h, col, kind in _CABINETS:
        fx = _FX + _UX * at
        fy = _FY + _UY * at
        cx = fx + _NX * (d / 2 + 0.12)                # back of the cabinet 12 cm off the wall
        cy = fy + _NY * (d / 2 + 0.12)
        if not (S_ok(cell, cx, cy)):
            continue
        z = float(ground(cx, cy))
        m.box("metal", (cx, cy, z + h / 2), (d, w, h), rot=_ROT, color=col)
        if kind == "atm":                              # dark screen on the front face
            sx = cx + _NX * (d / 2 + 0.03)
            sy = cy + _NY * (d / 2 + 0.03)
            a = (sx - _UX * 0.21, sy - _UY * 0.21, z + 1.00)
            b = (sx + _UX * 0.21, sy + _UY * 0.21, z + 1.00)
            c = (b[0], b[1], z + 1.32); dd = (a[0], a[1], z + 1.32)
            m.quad("glass", a, b, c, dd, "#1d2a33")
        if kind == "locker" and lod < 1:               # two door seams as thin dark boxes
            for s in (-1, 1):
                mx = cx + _UX * s * w / 4 + _NX * (d / 2 + 0.005)
                my = cy + _UY * s * w / 4 + _NY * (d / 2 + 0.005)
                m.box("metal", (mx, my, z + h / 2), (0.015, 0.02, h - 0.15), rot=_ROT, color="#3c4044", bottom=False)


def S_ok(cell, x, y):
    """Not inside a building and not in a traffic lane."""
    pt = Point(x, y)
    sf = surfaces(cell)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.covers(pt):
            return False
    return not roads.in_lane(x, y, .3)


# ---- props ------------------------------------------------------------------------
def place(cell):
    S = _Site(cell)
    r = rng(CELL, "place")

    # ---- bike racks at the mapped bicycle_parking (4360.96, -3066.02), along the facade
    for s in (-1.7, 1.7):
        x, y = 4360.96 + s * 0.996, -3066.02 - s * 0.083
        p = _spot(S, x, y, rad=2.5)
        if p:
            yield "furniture/bike_rack", p[0], p[1], S.z(*p), 355.0 + r.uniform(-4, 4), 1.0
    b = _spot(S, 4359.0, -3066.5, rad=2.5)
    if b:
        yield "furniture/bin_steel", b[0], b[1], S.z(*b), r.uniform(0, 360), 1.0

    # ---- benches on the footway west of Fantastiko
    FW = [(4284.1, -3069.9), (4288.6, -3011.9)]
    for s, side in ((18.0, -2.0), (40.0, -2.0)):
        q = _along(FW, s)
        if not q:
            continue
        x, y, dx, dy, nx, ny = q
        p = _spot(S, x + nx * side, y + ny * side)
        if not p:
            continue
        x, y = p
        rot = math.degrees(math.atan2(-ny * side, -nx * side)) + r.uniform(-5, 5)
        name = "furniture/bench_iron" if r.random() < 0.4 else "furniture/bench"
        yield name, x, y, S.z(x, y), rot, 0.94 + 0.12 * r.random()
        b2 = _spot(S, x + dx * 2.2, y + dy * 2.2, rad=2.0)
        if b2:
            yield ("furniture/bin_steel" if r.random() < 0.5 else "furniture/bin_stone"), b2[0], b2[1], S.z(*b2), r.uniform(0, 360), 1.0

    # ---- bins by the Fantastiko south entrance (main edge midpoint, 3.5 m out)
    for s in (-3.0, 3.0):
        x, y = 4339.0 + s * 0.998, -3005.5 - 3.5
        p = _spot(S, x, y, rad=3.5)
        if p:
            yield ("furniture/bin_steel" if r.random() < 0.5 else "furniture/bin_stone"), p[0], p[1], S.z(*p), r.uniform(0, 360), 1.0