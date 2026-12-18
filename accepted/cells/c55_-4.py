"""c55_-4: the seam between the retail strip on Iliya Beshkov and the two panel blocks
(162, 164): container groups by the staircases, benches and bins in the green court
between the blocks, worn paths from the car parks to the shop doors and the car wash.
"""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
      "playground": .06, "parking": .0, "carriageway": .0, "tram_bed": .0}
_ORDER = ("pavement", "path_paved", "path_unpaved", "playground", "parking", "carriageway", "grass", "yard", "wood")


def _cls(x, y, S):
    for k in _ORDER:
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return k
    return "grass"


def _spot(x, y, S):
    if R.in_lane(x, y, .3):
        q = R.push_out(x, y, .6)
        if q is None or math.dist(q, (x, y)) > 4:
            return None
        x, y = q
    return x, y, ground(x, y) + DZ.get(_cls(x, y, S), .02)


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "court")
    # ---- waste containers by the staircases of bl.162 (service side) and bl.164
    for (x0, y0), pair, a in (((9325.7, -2229.5), None, -65),
                              ((9343.0, -2237.6), (9343.7, -2239.1), -65),
                              ((9350.0, -2302.0), (9350.4, -2300.4), -75)):
        s = _spot(x0, y0, S)
        if s:
            yield "furniture/container", s[0], s[1], s[2], a + r.uniform(-4, 4), 1.0
        if pair is not None:
            s1 = _spot(pair[0], pair[1], S)
            if s1:
                yield "furniture/container", s1[0], s1[1], s1[2], a + r.uniform(-4, 4), 1.0
    # ---- benches and bins in the court between 162 and 164
    for x, y, rot in ((9338.0, -2280.0, -60), (9350.0, -2284.0, -60), (9366.5, -2231.0, 64)):
        s = _spot(x, y, S)
        if s:
            yield "furniture/bench_iron", s[0], s[1], s[2], rot + r.uniform(-5, 5), .95 + .1 * r.random()
    for x, y in ((9336.0, -2276.0), (9346.0, -2288.0), (9264.0, -2304.0), (9270.0, -2304.0)):
        s = _spot(x, y, S)
        if s:
            yield "furniture/bin_steel", s[0], s[1], s[2], r.uniform(0, 360), 1.0
    # ---- bike rack by the Ekont post office on Panda
    s = _spot(9234.6, -2262.7, S)
    if s:
        yield "furniture/bike_rack", s[0], s[1], s[2], 105, 1.0


def build(cell, m, lod):
    """Worn paths: car parks -> shops / car wash, and across the court between the blocks."""
    step = 2 if lod == 0 else 4
    for pts, w in (
        ([(9272, -2366), (9272, -2344), (9277, -2333)], 1.6),
        ([(9340, -2272), (9344, -2288), (9349, -2304)], 1.4),
        ([(9264, -2306), (9270, -2320), (9276, -2331)], 1.4),
        ([(9246, -2262), (9240, -2262), (9234, -2262)], 1.4),
        ([(9346, -2286), (9340, -2280), (9336, -2276)], 1.2),
    ):
        m.drape("soil", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), .08, step)