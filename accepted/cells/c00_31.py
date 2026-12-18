"""Cell c00_31 - the south end of Търново: a short shopping strip (restaurant "Търново 23",
a café row, small shops and a kiosk) with a 1970s brick and panel quarter behind it,
and the last houses of the old village on the hill to the north-east.

build(): the restaurant's pavement terrace (round tables, chairs, planters) and
         clothes poles with lines in the village yards.  lod >= 1 draws nothing.
place(): the street furniture the point data does not carry here - benches on the
         pavements, bins by the shops and the stop, two container groups, bollards
         in front of the restaurant, and fruit trees in the village gardens.
"""
import math
import shapely
from shapely.geometry import Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads

CELL = "c00_31"

# ---------------------------------------------------------------- site helper (same rules as gen/props/furniture.py)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_MAIN = ("primary", "secondary", "tertiary", "residential", "service",
         "unclassified", "living_street", "pedestrian")


class _Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self._roads = None

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y):
        """standable: not inside a building or on a carriageway, out of the traffic lane"""
        return self.cls(x, y) not in _BLOCK and not roads.in_lane(x, y, .25)

    def z(self, x, y, c):
        return float(ground(x, y)) + _DZ.get(c, 0.0)

    @property
    def roads(self):
        if self._roads is None:
            self._roads = [(shapely.LineString(r["pts"]), r) for r in D.in_cell("roads", self.cell)
                           if r["kind"] in _MAIN and len(r["pts"]) > 1]
        return self._roads

    def face(self, x, y):
        """rotation (deg) so the prop's +x points at the nearest main road"""
        best, bd = None, 1e18
        for g, r in self.roads:
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: bd, best = d, (q.x, q.y)
        if best is None: return 0.0
        return math.degrees(math.atan2(best[1] - y, best[0] - x))

    def road_ang(self, x, y):
        best, bd = None, 1e18
        for g, r in self.roads:
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd:
                bd, best = d, (q.x, q.y, g)
        if best is None: return 0.0
        qx, qy, g = best
        loc = shapely.line_locate_point(g, Point(qx, qy))
        r2 = shapely.line_interpolate_point(g, min(loc + 2, g.length))
        return math.degrees(math.atan2(r2.y - qy, r2.x - qx))


# ---------------------------------------------------------------- build: terrace, planters, clothes poles
def _table(m, x, y, z, r):
    """round café table: disc top, slim column, base plate"""
    m.box("plastic", (x, y, z + .74), (.78, .78, .04), rot=r, color="#8d8a80")
    m.box("metal_dark", (x, y, z + .38), (.09, .09, .72), rot=r)
    m.box("metal_dark", (x, y, z + .02), (.5, .5, .04), rot=r)


def _chair(m, x, y, z, rot):
    """plastic garden chair, seat + back + pedestal"""
    m.box("plastic", (x, y, z + .45), (.42, .42, .05), rot=rot, color="#7d8288")
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    bx, by = x - ca * .19, y - sa * .19                     # back sits behind the seat
    m.box("plastic", (bx, by, z + .68), (.05, .42, .46), rot=rot, color="#7d8288")
    m.box("plastic", (x, y, z + .22), (.30, .30, .44), rot=rot, color="#71767c")


def _planter(m, x, y, z, rot, r):
    m.box("concrete", (x, y, z + .27), (.72, .72, .54), rot=rot, color="#a9a396")
    m.box("soil", (x, y, z + .52), (.60, .60, .06), rot=rot, color="#5c4f3f")
    for i in range(3):                                       # a few dusty shrub tufts
        a = r.uniform(0, 2 * math.pi); rr = r.uniform(0, .18)
        m.box("hedge", (x + math.cos(a) * rr, y + math.sin(a) * rr, z + .68), (.30, .30, .34),
              rot=r.uniform(0, 360), color="#66704d")


def _clothesline(m, p0, p1, r):
    """two poles and a wire between them, with a couple of hung sheets"""
    za = ground(*p0); zb = ground(*p1)
    for (px, py), z0 in ((p0, za), (p1, zb)):
        m.tube("wood", [(px, py, z0), (px, py, z0 + 2.3)], .07, sides=5)
    L = math.dist(p0, p1)
    n = max(1, int(L / 1.6))
    for i in range(2):                                        # two wires
        v = .12 * i
        m.tube("metal_dark", [(p0[0], p0[1], za + 2.22 - v), (p1[0], p1[1], zb + 2.22 - v)], .012, sides=3)
    for i in range(n):                                        # sheets on the lower wire
        t = (i + .6) / (n + .2)
        x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
        zt = za + (zb - za) * t + 2.10
        w = r.uniform(.55, .85); h = r.uniform(.7, 1.0)
        a = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) + math.pi / 2
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        c = r.choice(["#b9b4a6", "#8f9aa3", "#a58f7d", "#c2bcab"])
        m.quad("fabric", (x - dx, y - dy, zt), (x + dx, y + dy, zt),
               (x + dx + r.uniform(-.06, .06), y + dy + r.uniform(-.06, .06), zt - h),
               (x - dx + r.uniform(-.06, .06), y - dy + r.uniform(-.06, .06), zt - h), color=c)


def build(cell, m, lod):
    if cell != CELL or lod >= 1:
        return
    S = _Site(cell)
    r = rng(cell, "cells")

    # --- the restaurant terrace on the pavement in front of w26650068 (Търново 23)
    fx, fy = -1722.72, 4676.03                               # front-edge midpoint, faces Търново
    nx, ny = .621, .783                                      # outward normal of that edge
    tx, ty = ny, -nx                                         # along the front
    for t, s in ((-2.6, .8), (.4, 1.6), (3.0, 1.0)):
        x, y = fx + tx * t + nx * 2.6, fy + ty * t + ny * 2.6
        if not S.ok(x, y): continue
        z = S.z(x, y, S.cls(x, y))
        _table(m, x, y, z, r.uniform(0, 360))
        for side in (-1, 1):
            cx, cy = x + tx * .8 * side, y + ty * .8 * side
            if not S.ok(cx, cy): continue
            _chair(m, cx, cy, S.z(cx, cy, S.cls(cx, cy)), math.degrees(math.atan2(-ty * side, -tx * side)))
    for t in (-4.2, 4.6):                                     # planters close the terrace ends
        x, y = fx + tx * t + nx * 2.4, fy + ty * t + ny * 2.4
        if not S.ok(x, y): continue
        _planter(m, x, y, S.z(x, y, S.cls(x, y)), r.uniform(0, 360), r)

    # --- clothes poles in the old village yards (houses of 1929/1936, north-east corner)
    for p0, p1 in (((-1625.8, 4799.4), (-1621.8, 4799.5)), ((-1613.8, 4789.5), (-1617.8, 4791.9))):
        if not (S.ok(*p0) and S.ok(*p1)): continue
        _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place: street furniture
def place(cell):
    if cell != CELL: return
    S = _Site(cell)
    r = rng(cell, "place")

    def bench(name, x, y, rot=None, k=1.0):
        if not S.ok(x, y): return
        yield name, x, y, S.z(x, y, S.cls(x, y)), (S.face(x, y) if rot is None else rot) + r.uniform(-4, 4), k

    def bin_(x, y, k=1.0):
        if not S.ok(x, y): return
        yield "furniture/bin_steel", x, y, S.z(x, y, S.cls(x, y)), r.uniform(0, 360), k

    # benches: pavement by the shops and the stop, one each in the two shop yards
    yield from bench("furniture/bench_iron", -1721.3, 4675.9)            # restaurant front
    yield from bench("furniture/bench_iron", -1674.6, 4639.1)            # kiosk, Търново side
    yield from bench("furniture/bench_iron", -1652.2, 4636.9)            # behind the bus stop
    yield from bench("furniture/bench", -1770.2, 4711.5, k=.96)          # yard of the shop row w26650227
    yield from bench("furniture/bench", -1628.1, 4636.8, k=1.0)          # by shop w26650329
    yield from bench("furniture/bench_iron", -1635.9, 4735.6, k=.94)     # village path, m1836824743

    # bins by the shops, the stop and the sheds
    yield from bin_(-1723.2, 4676.6)
    yield from bin_(-1675.8, 4639.9)
    yield from bin_(-1650.5, 4636.4)
    yield from bin_(-1678.2, 4626.2)
    yield from bin_(-1685.3, 4689.5)                                    # behind the café row

    # two groups of grey containers, aligned with the nearest road
    for bx, by in ((-1676.5, 4629.2), (-1628.4, 4742.5)):
        if not S.ok(bx, by): continue
        ang = S.road_ang(bx, by) + r.uniform(-6, 6)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(2):
            x, y = bx + ca * 1.6 * i, by + sa * 1.6 * i
            if not S.ok(x, y): continue
            yield "furniture/container", x, y, S.z(x, y, S.cls(x, y)), ang, 1.0
        if r.random() < .7:
            x, y = bx - sa * .9, by + ca * .9
            if S.ok(x, y): yield "furniture/trashbag", x, y, S.z(x, y, S.cls(x, y)), r.uniform(0, 360), r.uniform(.85, 1.1)

    # bollards across the terrace front, so cars do not climb the pavement
    for t in (-3.4, -.6, 2.2):
        x, y = -1722.72 + .783 * t + .621 * 4.6, 4676.03 - .621 * t + .783 * 4.6
        if not S.ok(x, y): continue
        yield "furniture/bollard", x, y, S.z(x, y, S.cls(x, y)), 0, 1.0

    # fruit trees in the village gardens
    for x, y, h in ((-1620.5, 4795.1, 4.2), (-1611.5, 4788.9, 3.8), (-1630.7, 4797.9, 4.4), (-1632.4, 4792.8, 3.6)):
        if not S.ok(x, y): continue
        c = S.cls(x, y)
        yield "trees/fruit", x, y, S.z(x, y, c), r.uniform(0, 360), h / 5.5 * r.uniform(.95, 1.05)