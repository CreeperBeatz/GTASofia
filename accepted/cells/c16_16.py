"""c16_16 (Centre, Krasno Selo North): the church grounds get flower beds and
benches, the Увекинд school yard goals, the ДГ №85 kindergarten a sandbox, and
the north-west green corner a worn path with benches. Sizes in metres;
everything sits on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c16_16"
_SF = None

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}

FLOWERS = ["#8f5a6e", "#a89458", "#96604a", "#7a5a86", "#a06a52", "#b8b4a0"]


def _sf():
    global _SF
    if _SF is None:
        _SF = surfaces(CELL)
    return _SF


def _cls(x, y):
    pt = Point(x, y)
    for k, g in _sf().items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(x, y):
    return ground(x, y) + _DZ.get(_cls(x, y) or "", 0.0)


def _runs(pts):
    out, run = [], []
    for p in pts:
        if R.in_lane(p[0], p[1], .5):
            if len(run) > 1:
                out.append(run)
            run = []
        else:
            run.append(p)
    if len(run) > 1:
        out.append(run)
    return out


def _bed(m, cx, cy, rx, ry, r):
    ring = [(cx + rx * math.cos(t), cy + ry * math.sin(t))
            for t in [2 * math.pi * i / 22 for i in range(22)]]
    m.drape("soil", Polygon(ring), .10, 2.0, "#7d7260")
    m.sweep("kerb", [(-.10, 0), (.10, 0), (.10, .16), (-.10, .16)], ring,
            lambda xs, ys: ground(xs, ys) + .06, closed=True, color="#b8b4aa")
    for i in range(60):
        t = r.uniform(0, 2 * math.pi); rr = math.sqrt(r.random()) * .82
        x, y = cx + rx * rr * math.cos(t), cy + ry * rr * math.sin(t)
        z0 = ground(x, y) + .10
        a = r.uniform(0, math.pi); dx, dy = math.cos(a) * .08, math.sin(a) * .08
        h = r.uniform(.15, .28)
        col = r.choice(FLOWERS)
        m.quad("flat", (x - dx, y - dy, z0), (x + dx, y + dy, z0), (x + dx, y + dy, z0 + h), (x - dx, y - dy, z0 + h), col)
        m.quad("flat", (x + dy, y - dx, z0), (x - dy, y + dx, z0), (x - dy, y + dx, z0 + h), (x + dy, y - dx, z0 + h), col)


def _goal(m, x, y, a_deg):
    a = math.radians(a_deg)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -math.sin(a), math.cos(a)
    z0 = ground(x, y)
    P = lambda u, v, z: (x + u * ux + v * nx, y + u * uy + v * ny, z0 + z)
    w, h, d = 2.5, 2.0, 1.1
    for s in (-1, 1):
        m.tube("metal", [P(s * w, 0, 0), P(s * w, 0, h)], .05, 5, "#e4e4e0")
        m.tube("metal", [P(s * w, 0, h), P(s * w, -d, .05)], .04, 5, "#d8d8d4")
        m.tube("metal", [P(s * w, 0, .05), P(s * w, -d, .05)], .04, 5, "#d8d8d4")
    m.tube("metal", [P(-w, 0, h), P(w, 0, h)], .05, 5, "#e4e4e0")
    m.tube("metal", [P(-w, -d, .05), P(w, -d, .05)], .04, 5, "#d8d8d4")


def _sandbox(m, cx, cy, s=5.0, rot=8.0):
    a = math.radians(rot)
    z0 = ground(cx, cy)
    for u, v, sx, sy in ((0, s / 2 + .06, s + .24, .12), (0, -s / 2 - .06, s + .24, .12),
                         (s / 2 + .06, 0, .12, s), (-s / 2 - .06, 0, .12, s)):
        x = cx + u * math.cos(a) - v * math.sin(a)
        y = cy + u * math.sin(a) + v * math.cos(a)
        m.box("wood", (x, y, z0 + .13), (sx, sy, .26), rot=rot, color="#8a6b4a")
    ring = [(cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a))
            for u, v in ((-s / 2, -s / 2), (s / 2, -s / 2), (s / 2, s / 2), (-s / 2, s / 2))]
    m.drape("sand", Polygon(ring), .12, 1.0, "#c8b184")


def build(cell, m, lod):
    if lod > 0:
        return                                   # ground-level detail only from close in
    r = rng(cell, "c1616")

    # ---- church grounds (landuse=religious round the church at 1591,1683)
    _bed(m, 1560, 1676, 3.0, 2.0, r)
    _bed(m, 1590, 1650, 2.6, 1.8, r)

    # ---- Увекинд school yard: two goals in the strip south of the building
    _goal(m, 1538, 1651, 90)
    _goal(m, 1556, 1651, 90)

    # ---- ДГ №85 kindergarten sandbox in its yard
    _sandbox(m, 1541, 1782, 5.0, 8)

    # ---- north-west green corner: worn path from the gate to the bin
    for run in _runs([(1424, 1772), (1438, 1782), (1450, 1790)]):
        m.ribbon("grass_dry", run, 1.2, lambda xs, ys: ground(xs, ys) + .07, "#cfc39a")


def place(cell):
    r = rng(cell, "c1616p")

    # ---- church grounds benches (none are mapped)
    for x, y, rot in ((1566, 1672, 90), (1586, 1664, 180), (1598, 1700, 270), (1550, 1658, 30)):
        if R.in_lane(x, y, .6):
            continue
        yield "furniture/bench_iron", x, y, _z(x, y), rot + r.uniform(-5, 5), .94 + .12 * r.random()

    # ---- school yard bench by the goals
    for x, y, rot in ((1522, 1638, 90), (1534, 1646, 0)):
        if R.in_lane(x, y, .6):
            continue
        yield "furniture/bench", x, y, _z(x, y), rot + r.uniform(-4, 4), .95 + .1 * r.random()

    # ---- kindergarten bench facing the sandbox
    if not R.in_lane(1548, 1777, .6):
        yield "furniture/bench", 1548, 1777, _z(1548, 1777), 150 + r.uniform(-4, 4), .95 + .1 * r.random()

    # ---- north-west corner benches by the worn path
    for x, y, rot in ((1440, 1786, 300), (1452, 1795, 280)):
        if R.in_lane(x, y, .6):
            continue
        yield "furniture/bench_iron", x, y, _z(x, y), rot + r.uniform(-5, 5), .94 + .12 * r.random()

    # ---- one bin at the church entrance
    if not R.in_lane(1566, 1690, .6):
        yield "furniture/bin_steel", 1566, 1690, _z(1566, 1690), r.uniform(0, 360), 1.0