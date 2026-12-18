"""c16_08: the sports grounds and the south part of ж.к. Иван Вазов.
A gravel maintenance path around the big pitch, worn desire lines from the
panel blocks to the nearest pavement, benches / bins / bike racks around the
courtyards and the pitch, a drinking fountain by the sports centre."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads

PAV = ("pavement", "path_paved")
GRASS = ("grass", "yard", "wood", "playground", "pitch", "flowerbed")

DESIRES = ["w166218856", "w166218880", "w166218870", "w166218875", "w166219004",
           "w166219011", "w166216867", "w504041650"]

PLACES = [
    ("furniture/bench", 1546.0, 96.0, 0), ("furniture/bench", 1556.0, 92.0, 0),
    ("furniture/bench", 1549.0, 58.0, 0), ("furniture/bench", 1460.0, 62.0, 0),
    ("furniture/bench", 1500.0, 150.0, 0),
    ("furniture/bin_steel", 1576.0, 94.0, 0), ("furniture/bin_steel", 1577.0, 96.0, 0),
    ("furniture/bin_steel", 1500.0, 120.0, 0), ("furniture/bin_steel", 1470.0, 80.0, 0),
    ("furniture/bin_steel", 1543.0, 100.0, 0),
    ("furniture/bike_rack", 1574.0, 92.0, 90), ("furniture/bike_rack", 1575.0, 93.0, 90),
    ("furniture/drinking_fountain", 1418.0, 137.0, 0),
    ("trees/shrub", 1520.0, 100.0, 0), ("trees/shrub", 1524.0, 103.0, 0),
    ("trees/shrub", 1552.0, 47.0, 0),
]


def _sf(cell):
    return {k: g for k, g in surfaces(cell).items() if g is not None and not g.is_empty}


def _z(sf, x, y):
    pt = Point(x, y)
    for k in PAV:
        if k in sf and sf[k].contains(pt):
            return ground(x, y) + .13
    for k in GRASS:
        if k in sf and sf[k].contains(pt):
            return ground(x, y) + .06
    if "path_unpaved" in sf and sf["path_unpaved"].contains(pt):
        return ground(x, y) + .02
    return ground(x, y)


def _desire(m, sf, poly, w):
    keys = [k for k in PAV if k in sf]
    if not keys:
        return
    pu = shapely.union_all([sf[k] for k in keys])
    pts = np.asarray(poly.exterior.coords)
    d = shapely.distance(shapely.points(pts), pu)
    i = int(d.argmin())
    if d[i] > 30 or d[i] < 1:
        return
    a = Point(pts[i])
    pb = pu.boundary
    b = pb.interpolate(pb.project(a))
    if a.distance(b) > 30:
        return
    m.drape("gravel", LineString([a, b]).buffer(w / 2, cap_style=2), .08, 2.0)


def build(cell, m, lod):
    if lod:
        return
    sf = _sf(cell)
    r = rng(cell, "desire")
    for bid in DESIRES:
        b = D.by_id.get(bid)
        if b is not None:
            _desire(m, sf, b.poly(), 1.2 + .4 * r.random())
    # gravel maintenance path around the biggest pitch
    pit = sf.get("pitch")
    if pit is not None and not pit.is_empty:
        parts = list(getattr(pit, "geoms", [pit]))
        big = max(parts, key=lambda g: g.area)
        ring = big.buffer(1.6, join_style=2).difference(big)
        if ring.area > 20:
            m.drape("gravel", ring, .08, 2.5)


def place(cell):
    sf = _sf(cell)
    near = cell_box(cell).buffer(10)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(hs)
    for n, x, y, rot in PLACES:
        if roads.in_lane(x, y, .35) or hs.contains(Point(x, y)):
            continue
        yield n, x, y, _z(sf, x, y), rot, 1.0