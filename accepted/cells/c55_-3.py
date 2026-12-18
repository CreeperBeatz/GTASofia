"""c55_-3: courtyard of blk. 76 / 76A / 161 (zh. k. Druzhba 1) and the pitch.

What the generic modules leave empty here: the playground at the mapped point has no
equipment, the lawns between the blocks have no benches or bins, and the grass wears
bare paths from the staircases to the pitch and the playground.
"""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

# standing height of each ground class (docs/CONTRACT.md)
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
    """(x, y, z) on a free spot outside traffic lanes, or None."""
    if R.in_lane(x, y, .3):
        q = R.push_out(x, y, .6)
        if q is None or math.dist(q, (x, y)) > 4:
            return None
        x, y = q
    return x, y, ground(x, y) + DZ.get(_cls(x, y, S), .02)


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "court")
    # ---- playground at the mapped point (9281.7, -2161.2)
    for nm, x, y, rot in (("furniture/swing", 9279.0, -2160.0, 20), ("furniture/slide", 9284.5, -2162.5, 200),
                          ("furniture/climbing_frame", 9282.0, -2166.5, 90), ("furniture/spring_rider", 9276.5, -2164.5, 140)):
        s = _spot(x, y, S)
        if s:
            yield nm, s[0], s[1], s[2], rot + r.uniform(-8, 8), 1.0
    # ---- benches under the limes along the courtyard path and at the sheltered stop
    for x, y, rot in ((9244.0, -2153.0, 60), (9321.5, -2146.0, -115), (9236.0, -2136.0, 30), (9243.0, -2126.0, 30)):
        s = _spot(x, y, S)
        if s:
            yield "furniture/bench_iron", s[0], s[1], s[2], rot + r.uniform(-5, 5), .95 + .1 * r.random()
    # ---- bins by the staircases of bl.161
    for x, y in ((9235.0, -2167.0), (9249.0, -2147.0), (9258.0, -2131.0)):
        s = _spot(x, y, S)
        if s:
            yield "furniture/bin_steel", s[0], s[1], s[2], r.uniform(0, 360), 1.0
    # ---- waste container groups at the service side of bl.161 (pairs side by side)
    for (x0, y0), (x1, y1), a in (((9226.0, -2184.0), (9227.0, -2183.0), 45), ((9245.0, -2148.0), (9246.0, -2149.0), -45)):
        s = _spot(x0, y0, S)
        s1 = _spot(x1, y1, S)
        if s and s1:
            yield "furniture/container", s[0], s[1], s[2], a + r.uniform(-4, 4), 1.0
            yield "furniture/container", s1[0], s1[1], s1[2], a + r.uniform(-4, 4), 1.0


def build(cell, m, lod):
    """Worn dirt paths people actually take: staircases -> pitch -> playground."""
    step = 2 if lod == 0 else 4
    for pts, w in (
        ([(9248, -2149), (9252, -2145), (9260, -2147), (9266, -2150), (9276, -2158), (9281, -2161)], 1.6),
        ([(9234, -2170), (9239, -2163), (9244, -2154), (9248, -2149)], 1.4),
        ([(9257, -2133), (9253, -2137), (9249, -2143), (9248, -2149)], 1.4),
        ([(9300, -2158), (9290, -2160), (9283, -2162)], 1.2),
        ([(9244, -2005), (9244, -1999.4)], 1.2),
    ):
        m.drape("soil", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), .08, step)