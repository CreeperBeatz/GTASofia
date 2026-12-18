"""c20_06 - Lozenets Centre: the courtyard between Dimitar Hadzhikoncev and Vezhen streets.

The big grass court in the middle of the block is where the slab buildings (Vezhen 25/27),
the garages and the shops along the boulevards all meet. People cut across it: three worn
earth paths join the pavement on the west side to the garage yard on the east, with a branch
south to the waste containers and a branch north to the older houses. A few benches stand
by the trees and at the Spartak bus stop, where nothing is mapped.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ground my new surfaces may be laid on: only soft ground, never paved or built
_SOFT = ("grass", "yard", "bare", "wood")
_HARD = ("building", "cut", "carriageway", "pavement", "path_paved", "cycleway", "steps", "tram_bed", "water", "parking")

# the three worn paths through the central court (x, y), 1.8 m wide trodden earth
PATHS = [
    # west pavement -> across the court -> garage yard, past the trees
    [(2264.0, -280.0), (2274.0, -286.5), (2288.5, -284.5), (2300.0, -280.5),
     (2312.0, -277.5), (2322.0, -274.5), (2331.0, -273.0)],
    # branch south to the waste containers and the south court
    [(2288.5, -284.5), (2292.0, -295.0), (2297.0, -306.0), (2299.5, -316.0), (2300.0, -323.0)],
    # branch north-west to the older houses row
    [(2274.0, -286.5), (2275.5, -275.0), (2276.5, -264.0), (2277.5, -258.0)],
]

# seats: (x, y, rot_deg) - checked free at build time
BENCHES = [
    (2206.4, -219.3, 180.0),    # by the Spartak bus stop, facing the road
    (2288.8, -283.4, 270.0),    # under the tree at the path crossing, facing the path
    (2332.2, -275.8, 180.0),    # garage yard, by the tree, facing the court
    (2298.4, -324.4, 90.0),     # south end by the containers, facing back up the court
]


def _soft(cell):
    gs = [g for k, g in surfaces(cell).items() if k in _SOFT and g is not None and not g.is_empty]
    hard = [g for k, g in surfaces(cell).items() if k in _HARD and g is not None and not g.is_empty]
    a = unary_union(gs).difference(unary_union(hard)) if gs else None
    return a


def _clip(cell, g, a):
    if a is None:
        return None
    g = g.intersection(a).intersection(cell_box(cell).buffer(1.0))
    return g if (not g.is_empty and g.area >= 2.0) else None


def _z(cell, x, y):
    sf = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("grass", .06), ("wood", .06), ("yard", 0.0)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return float(ground(x, y)) + dz
    return float(ground(x, y))


def _free(cell, x, y):
    if R.in_lane(x, y, .3):
        return False
    p = Point(x, y)
    for b in D.buildings:
        poly = Polygon(b["ring"])
        if poly.buffer(-0.4).contains(p):
            return False
    return True


def build(cell, m, lod):
    if lod > 1:
        return
    a = _soft(cell)
    if a is None:
        return
    r = rng(cell, "paths")
    for pts in PATHS:
        line = LineString(pts)
        g = _clip(cell, line.buffer(r.uniform(.85, 1.0), cap_style=2), a)
        if g is not None:
            # worn earth a little above the grass it crosses, never below
            m.drape("soil", g, .09, step=4)


def place(cell):
    for x, y, rot in BENCHES:
        if not _free(cell, x, y):
            continue
        yield "furniture/bench_iron", x, y, _z(cell, x, y), rot + rng(x, y, "seat").uniform(-4, 4), 1.0