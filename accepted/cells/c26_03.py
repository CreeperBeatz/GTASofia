"""The wooded slope south of бул. Вапцаров and the Криchim row (c26_03).

The forest edge below the boulevard is used as a garden by the people on the
row: a worn clearing with a paved sitting place and benches, a couple of worn
paths through the trees, shrubs. Heights from ground(x, y); nothing in the
traffic lanes, nothing in the buildings.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

PATH_W = 1.4
PATH_DZ = 0.075
PAVE_DZ = 0.14

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": 0.0, "bare": 0.0}


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, Point(x, y)):
            return k
    return None


def build(cell, m, lod):
    if lod > 1:
        return
    step = 2 if lod == 0 else 6
    # ---- sitting place in the clearing below the boulevard
    m.drape("paving", Point(3497, -941).buffer(2.6, 16), PAVE_DZ, step)
    # ---- worn paths through the clearing and along the trees
    m.drape("soil", LineString([(3495, -942), (3502, -944.5), (3510, -943)]).buffer(PATH_W / 2, cap_style=2), PATH_DZ, step, "#b7a88b")
    m.drape("soil", LineString([(3503, -826), (3510, -824), (3518, -824)]).buffer(PATH_W / 2, cap_style=2), PATH_DZ, step, "#b7a88b")


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    r = rng(cell, "slope")
    # ---- benches with a view over the trees, and by the Криchim pavement
    yield "furniture/bench_iron", 3497.5, -941.5, z(3497.5, -941.5), 150, 1.0
    yield "furniture/bench", 3501.0, -940.0, z(3501, -940), -30, 1.0
    yield "furniture/bench_iron", 3519.0, -930.5, z(3519, -930.5), 120, 1.0
    yield "furniture/bench", 3503.5, -825.0, z(3503.5, -825), 90, 1.0
    # ---- bins where the clearing is used
    yield "furniture/bin_steel", 3499.5, -939.5, z(3499.5, -939.5), 0, 1.0
    yield "furniture/bin_steel", 3505.5, -825.5, z(3505.5, -825.5), 0, 1.0
    # ---- shrubs at the edges of the clearing
    for x, y in ((3494.0, -943.5), (3496.0, -944.0), (3508.0, -944.5)):
        yield "trees/shrub", x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.3)