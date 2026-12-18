"""c17_17 (Krasno Selo north, east half): the three billboards the data maps but
nothing builds, the cafe terrace on the pedestrian plaza, the ПЧМГ school yard
goals, the kindergarten branch sandbox and its play set, benches round the plaza,
a worn line across the north grass. Sizes in metres; on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R
from signs import sign_uv

CELL = "c17_17"
_SF = None

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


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


def _billboard(m, x, y, a_deg, key, r):
    """Steel post billboard: two posts, dark back frame, poster face with atlas uv."""
    a = math.radians(a_deg)
    ux, uy = math.cos(a), math.sin(a)              # panel width direction
    nx, ny = -math.sin(a), math.cos(a)             # front normal
    z0 = ground(x, y)
    W, zb, zt = 3.4, 2.35, 4.55
    for s in (-1, 1):
        px, py = x + s * 1.3 * ux, y + s * 1.3 * uy
        m.tube("metal_dark", [(px, py, z0), (px, py, z0 + 2.5)], .09, 6, "#565b60")
    m.box("metal_dark", (x, y, z0 + (zb + zt) / 2), (W + .12, .14, zt - zb + .12), rot=a_deg, color="#4e5358")
    o = .09                                          # poster sticks out of the frame
    A = (x + W / 2 * ux + o * nx, y + W / 2 * uy + o * ny, z0 + zb)
    B = (x - W / 2 * ux + o * nx, y - W / 2 * uy + o * ny, z0 + zb)
    C = (x - W / 2 * ux + o * nx, y - W / 2 * uy + o * ny, z0 + zt)
    Dd = (x + W / 2 * ux + o * nx, y + W / 2 * uy + o * ny, z0 + zt)
    m.quad("sign", A, B, C, Dd, uv=sign_uv(key))
    m.box("metal_dark", (x, y + .0, z0 + zt + .12), (W + .3, .5, .06), rot=a_deg, color="#565b60")   # rain hood


def _parasol(m, x, y, z0, col, r):
    m.tube("wood", [(x, y, z0), (x, y, z0 + 2.5)], .035, 6, "#8a6b4a")
    m.revolve("fabric", [(1.30, 2.10), (.05, 2.52), (1.22, 2.17)], (x, y, z0), 10, col)


def _table(m, x, y, z0):
    m.revolve("metal", [(.05, 0), (.05, .72), (.45, .72), (.45, .76), (.05, .76)], (x, y, z0), 10, "#9aa0a4")
    for s in (-1, 1):
        m.box("plastic", (x + s * .8, y, z0 + .42), (.42, .42, .06), color="#7a8288")
        m.box("plastic", (x + s * .98, y, z0 + .62), (.06, .42, .40), color="#7a8288")


def _goal(m, x, y, a_deg):
    """Youth football goal: white tube frame, 5 m wide, no net."""
    a = math.radians(a_deg)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -math.sin(a), math.cos(a)
    z0 = ground(x, y)
    P = lambda u, v, z: (x + u * ux + v * nx, y + u * uy + v * ny, z0 + z)
    w, h, d = 2.5, 2.0, 1.1
    for s in (-1, 1):
        m.tube("metal", [P(s * w, 0, 0), P(s * w, 0, h)], .05, 5, "#e4e4e0")            # posts
        m.tube("metal", [P(s * w, 0, h), P(s * w, -d, .05)], .04, 5, "#d8d8d4")          # back struts
        m.tube("metal", [P(s * w, 0, .05), P(s * w, -d, .05)], .04, 5, "#d8d8d4")        # side base
    m.tube("metal", [P(-w, 0, h), P(w, 0, h)], .05, 5, "#e4e4e0")                        # crossbar
    m.tube("metal", [P(-w, -d, .05), P(w, -d, .05)], .04, 5, "#d8d8d4")                  # back base


def _sandbox(m, cx, cy, s=5.0, rot=12.0):
    """Kindergarten sandbox: timber boards round a sand pad."""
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
    r = rng(cell, "c1717")

    # ---- the three billboards the data maps
    for (x, y, a), key in (((1658, 1891, 270), "poster_sale"),
                           ((1677, 1953, 90), "poster_concert"),
                           ((1649, 1931, 270), "poster_loto")):
        _billboard(m, x, y, a, key, r)

    # ---- cafe terrace on the pedestrian plaza seating
    for x, y, col in ((1632, 1902, "#b0563c"), (1637.5, 1906, "#c9c2b0"), (1641, 1901, "#8a9ab0")):
        z0 = _z(x, y)
        _table(m, x, y, z0)
    _parasol(m, 1632, 1902, _z(1632, 1902), "#b0563c", r)
    _parasol(m, 1641, 1901, _z(1641, 1901), "#c9c2b0", r)

    # ---- ПЧМГ school yard: two goals in the open pocket east of the building
    _goal(m, 1762, 1810, 90)
    _goal(m, 1780, 1812, 90)

    # ---- kindergarten branch sandbox (NE corner of its yard, north of the building)
    _sandbox(m, 1785, 1923, 5.0, 12)

    # ---- worn line across the north grass, plaza to the meadow
    pts = [(1630, 1950), (1620, 1963), (1611, 1974)]
    run = [p for p in pts if not R.in_lane(p[0], p[1], .5)]
    if len(run) > 1:
        m.ribbon("grass_dry", run, 1.0, lambda xs, ys: ground(xs, ys) + .07, "#cfc39a")


def place(cell):
    r = rng(cell, "c1717p")

    # ---- benches round the plaza beyond the mapped cluster
    for x, y, rot in ((1620, 1921, 90), (1628, 1941, 0), (1637, 1949, 350), (1610, 1972, 300)):
        if R.in_lane(x, y, .6):
            continue
        yield "furniture/bench_iron", x, y, _z(x, y), rot + r.uniform(-5, 5), .94 + .12 * r.random()

    # ---- school yard bench by the goals
    for x, y, rot in ((1770, 1814, 180),):
        if R.in_lane(x, y, .6):
            continue
        yield "furniture/bench", x, y, _z(x, y), rot + r.uniform(-4, 4), .95 + .1 * r.random()

    # ---- play set for the kindergarten branch (no playground area is mapped)
    for nm, x, y, rot in (("slide", 1781, 1928, 200), ("swing", 1791, 1927, 20)):
        if R.in_lane(x, y, .6):
            continue
        yield f"furniture/{nm}", x, y, _z(x, y), rot, 1.0

    # ---- one bench in the north grass meadow
    if not R.in_lane(1614, 1980, .6):
        yield "furniture/bench_iron", 1614, 1980, _z(1614, 1980), 310 + r.uniform(-5, 5), 1.0