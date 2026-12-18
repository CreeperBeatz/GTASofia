"""c37_09 — Geo Milev South, east cell: blk 240 (1988), blk 30 (1961), the old two-
storey houses and shops along the Шипченски проход side. The big blocks own the
streets; the life is in the courtyards between the old low houses — worn dirt paths
from the gate to the doors, clothes lines strung between the houses, bins by the
block entrance. This file adds those courtyards plus a few benches and racks."""
import math
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---- colours ----------------------------------------------------------------------
SOIL = "#a4906c"
GRAVEL = "#b3ab99"
DZ = 0.09
POLE = "#7c8286"          # grey-green painted steel, like the lamp posts
WIRE = "#3a3d40"
CLOTH = ("#b9c4c9", "#cfc4b2", "#a8b0a0", "#c9b8ae")     # muted sheets on the line

# worn paths: lift gate to the first court, and the small court behind the shop row
PATHS = [[(5655, 345), (5661, 343), (5667, 339), (5671, 335)],         # lift gate to the court
         [(5660, 365), (5662, 359), (5663, 352)]]                      # court east of the houses
JUNCTIONS = [(5655, 345), (5663, 352)]
# clothes lines (x0, y0, x1, y1): between w111459160 and the service block, and
# between the shop row and blk 1
LINES = [(5666.5, 334.5, 5680.5, 334.5), (5716.5, 208, 5716.5, 225)]

BENCHES = [(5610, 350, 20), (5710, 325, 260)]
BINS = [("container_green", 5735, 305, -15), ("bin_steel", 5666, 336, 0)]
BIKES = [(5644, 303, 0)]


def _bldgs(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return [b for b in D.buildings if b.poly().intersects(sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30))]


def _ok(blds, x, y, gap=0.35):
    if RO.in_lane(x, y, gap):
        return False
    p = Point(x, y)
    return not any(b.poly().covers(p) for b in blds)


def _zg(x, y):
    return float(ground(x, y))


def _line(m, a, b, r, lod):
    """one clothes line: two steel poles, a sagging wire, a few sheets (lod 0 only)"""
    h = 2.3
    za, zb = _zg(*a), _zg(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + h)], 0.035, 6, POLE)
    n = 8
    pts = []
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + h - 0.10 - 0.14 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.008, 4, WIRE)
    if lod == 0:                                             # sheets hanging on the line
        L = math.dist(a, b)
        for k in range(r.randrange(2, 4)):
            t = r.uniform(0.15, 0.85)
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            zt = za + (zb - za) * t + h - 0.10 - 0.14 * math.sin(math.pi * t)
            wd, ln = r.uniform(0.7, 1.1), r.uniform(0.8, 1.3)
            col = CLOTH[r.randrange(len(CLOTH))]
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            ca, sa = math.cos(ang) * wd / 2, math.sin(ang) * wd / 2
            m.quad("fabric", (x - ca, y - sa, zt), (x + ca, y + sa, zt),
                   (x + ca, y + sa, zt - ln), (x - ca, y - sa, zt - ln), col)


def build(cell, m, lod):
    r = rng(cell, "court")
    blds = _bldgs(cell)
    for pts in PATHS:
        m.ribbon("soil", pts, 1.7 * r.uniform(0.9, 1.1), z=lambda xs, ys: ground(xs, ys) + DZ, color=SOIL)
    for x, y in JUNCTIONS:                                   # gravel pad at the gate
        ring = [(x + (1.4 + r.uniform(-0.3, 0.3)) * math.cos(a),
                 y + (1.1 + r.uniform(-0.2, 0.2)) * math.sin(a))
                for a in [2 * math.pi * k / 7 for k in range(7)]]
        m.polygon("gravel", ring, z=lambda xs, ys: ground(xs, ys) + DZ + 0.02, color=GRAVEL)
    if lod == 0:
        for x0, y0, x1, y1 in LINES:
            a, b = (x0, y0), (x1, y1)
            if _ok(blds, *a, 0.3) and _ok(blds, *b, 0.3):
                _line(m, a, b, rng(round(a[0]), round(a[1]), "cl"), lod)


def place(cell):
    blds = _bldgs(cell)
    for x, y, rot in BENCHES:
        if _ok(blds, x, y):
            yield "furniture/bench_iron", x, y, _zg(x, y) + 0.06, rot + rng(x, y, "br").uniform(-5, 5), 1.0
    for name, x, y, rot in BINS:
        if _ok(blds, x, y, 0.6):
            yield "furniture/" + name, x, y, _zg(x, y) + 0.06, rot + rng(x, y, "bn").uniform(-6, 6), 1.0
            if name.startswith("container"):                 # a bag that did not fit
                bx, by = x + 1.5, y + 0.4
                if _ok(blds, bx, by, 0.6):
                    yield "furniture/trashbag", bx, by, _zg(bx, by) + 0.06, rng(x, y, "tb").uniform(0, 360), r_scale(rng(x, y, "tb"))
    for x, y, rot in BIKES:
        if _ok(blds, x, y, 0.6):
            yield "furniture/bike_rack", x, y, _zg(x, y) + 0.06, rot, 1.0


def r_scale(r):
    return r.uniform(0.8, 1.15)