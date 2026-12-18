"""Cell c-2_-2 — east of Studentski grad: the new Royal Park residence with its gate,
1980s four-storey blocks along Карамфил and Прохлада, garage co-ops, the
"Българанче" kindergarten and the small stream down the middle.

build() adds worn soil desire lines (kindergarten to the pavement, blocks to their
street).  place() adds the two ring-road stop signs the data maps as plain "stop"
points, the kindergarten playground, benches, bins, containers and the bollards
that guard the residence parking entrance.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points

from ks import D, Mesh, ground, rng, surfaces

# ---------------------------------------------------------------- constants
PATH_DZ = 0.08           # worn soil paths above terrain
PATH_HALF_W = 1.0
KDG = "w353241899"       # the kindergarten
BOLLARDS = ((-2154.0, -1958.5), (-2150.5, -1955.0), (-2148.5, -1956.0))   # guard the parking entrance

_S = {}


def _sf(cell):
    if cell not in _S:
        _S[cell] = surfaces(cell)
    return _S[cell]


_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13,
       "yard": 0.06, "grass": 0.06, "bare": 0.06, "industrial": 0.06}


def _z(cell, x, y):
    S = _sf(cell)
    p = Point(x, y)
    for k in ("pavement", "path_paved", "cycleway", "carriageway", "yard", "grass", "bare", "industrial"):
        g = S.get(k)
        if g is not None and g.covers(p):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


def _bld(cell, bid):
    return next((b for b in D.buildings if b["cell"] == cell and b["id"] == bid), None)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    S = _sf(cell)
    step = 2.0 if lod == 0 else 4.0
    blds = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell])
    cut = shapely.union_all([S[k] for k in ("building", "carriageway", "pavement", "path_paved", "cycleway", "water") if k in S])
    pav = shapely.union_all([S[k] for k in ("pavement", "path_paved") if k in S])
    if pav.is_empty:
        return m

    # worn desire lines: from the door side of a block to the nearest pavement
    for bid, maxlen in ((KDG, 12), ("w353241875", 26), ("w430867105", 26), ("w353242806", 26), ("w430867206", 22)):
        b = _bld(cell, bid)
        if b is None:
            continue
        c = Point(b["centre"])
        q = nearest_points(c, pav)[1]
        if c.distance(q) > maxlen:
            continue
        seg = LineString([(c.x, c.y), (q.x, q.y)]).buffer(PATH_HALF_W, cap_style=2)
        m.drape("soil", seg.difference(cut).difference(blds.buffer(-0.05)), dz=PATH_DZ, step=step)
    return m


# ---------------------------------------------------------------- place
def place(cell):
    # the two ring-road stops mapped as plain points get their СПИРКА pole
    yield "furniture/bus_sign", -2036.5, -1847.5, _z(cell, -2036.5, -1847.5), 55.0, 1.0
    yield "furniture/bus_sign", -2089.5, -1836.0, _z(cell, -2089.5, -1836.0), -12.0, 1.0

    # kindergarten "Българанче": playground in the east yard, bench and bin by the door
    yield "furniture/swing", -2158.0, -1843.0, _z(cell, -2158.0, -1843.0), 115.0, 1.0
    yield "furniture/slide", -2161.0, -1841.0, _z(cell, -2161.0, -1841.0), 200.0, 1.0
    yield "furniture/bench", -2178.0, -1858.0, _z(cell, -2178.0, -1858.0), 68.0, 1.0
    yield "furniture/bin_steel", -2176.0, -1858.6, _z(cell, -2176.0, -1858.6), 0.0, 1.0

    # waste containers by the two garage co-ops
    yield "furniture/container", -2163.0, -1878.0, _z(cell, -2163.0, -1878.0), 146.0, 1.0
    yield "furniture/container", -2035.0, -1898.0, _z(cell, -2035.0, -1898.0), 18.0, 1.0

    # bollards guarding the Royal Park parking entrance
    for x, y in BOLLARDS:
        yield "furniture/bollard", x, y, _z(cell, x, y), 0.0, 1.0