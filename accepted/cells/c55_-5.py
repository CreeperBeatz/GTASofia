"""c55_-5: the retail / workshop strip on the boulevard. Small things the street needs:
bins by the shop doors, a bench at the stop, shrubs planted on the empty lawn edge,
worn paths from the crossing and the stop to the pavilions and the middle road.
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
    r = rng(cell, "street")
    # ---- bins by the shop doors of the two pavilions
    for x, y in ((9216.0, -2581.0), (9219.0, -2570.0), (9216.0, -2590.0)):
        s = _spot(x, y, S)
        if s:
            yield "furniture/bin_steel", s[0], s[1], s[2], r.uniform(0, 360), 1.0
    # ---- bench at the stop on the boulevard, facing the road
    s = _spot(9240.6, -2577.6, S)
    if s:
        yield "furniture/bench_iron", s[0], s[1], s[2], 160 + r.uniform(-4, 4), 1.0
    # ---- shrubs planted on the lawn edge along the shop line (a planted strip, not random)
    for x, y in ((9222.0, -2568.0), (9224.0, -2571.0), (9226.0, -2572.0), (9228.0, -2574.0), (9230.0, -2572.0)):
        s = _spot(x, y, S)
        if s:
            yield ("trees/shrub" if r.random() < .5 else "trees/shrub_b"), s[0], s[1], s[2], r.uniform(0, 360), .8 + .4 * r.random()
    # ---- a bin where the lawn path meets the stop
    s = _spot(9241.0, -2580.0, S)
    if s:
        yield "furniture/bin_steel", s[0], s[1], s[2], r.uniform(0, 360), 1.0


def build(cell, m, lod):
    """Worn paths from the signals / stop to the pavilions and out to the middle road."""
    step = 2 if lod == 0 else 4
    for pts, w in (
        ([(9214, -2568), (9212.5, -2575), (9213, -2579), (9215, -2581), (9216, -2588)], 1.4),
        ([(9241, -2578), (9236, -2576), (9230, -2572), (9224, -2571)], 1.2),
    ):
        m.drape("soil", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), .08, step)