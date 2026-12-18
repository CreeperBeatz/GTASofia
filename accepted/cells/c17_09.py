"""c17_09: the school / sports-school yard, the college buildings and the
market corner at the north of бул. България. Bike racks and benches in the
school yard, an info board and benches at the college plaza, bins at the
market, worn gravel desire lines from the blocks to the nearest pavement."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads

PAV = ("pavement", "path_paved")
GRASS = ("grass", "yard", "wood", "playground", "pitch", "flowerbed")

DESIRES = ["w166217883", "w313574868", "w313574867", "w166215143", "w166219051",
           "w166218261", "w303550721", "w1553887026", "w1460836051", "w1584409928",
           "w166214268", "w166216734", "w363384294"]

PLACES = [
    ("furniture/bike_rack", 1690.0, 237.0, 0), ("furniture/bike_rack", 1692.0, 237.0, 0),
    ("furniture/bike_rack", 1694.0, 237.0, 0), ("furniture/bike_rack", 1696.0, 237.0, 0),
    ("furniture/bench", 1688.0, 256.0, 0), ("furniture/bench", 1694.0, 262.0, 0),
    ("furniture/bench", 1702.0, 252.0, 0), ("furniture/bench", 1680.0, 352.0, 0),
    ("furniture/bench", 1684.0, 353.0, 0), ("furniture/bench", 1630.0, 348.0, 0),
    ("furniture/bin_steel", 1694.0, 240.0, 0), ("furniture/bin_steel", 1700.0, 241.0, 0),
    ("furniture/bin_steel", 1682.0, 350.0, 0), ("furniture/bin_steel", 1628.0, 350.0, 0),
    ("furniture/bin_steel", 1632.0, 360.0, 0),
    ("furniture/info_board", 1678.0, 351.0, 90),
    ("furniture/drinking_fountain", 1697.0, 246.0, 0),
    ("trees/shrub", 1648.0, 308.0, 0), ("trees/shrub", 1650.0, 311.0, 0),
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


def place(cell):
    sf = _sf(cell)
    near = cell_box(cell).buffer(10)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(hs)
    for n, x, y, rot in PLACES:
        if roads.in_lane(x, y, .35) or hs.contains(Point(x, y)):
            continue
        yield n, x, y, _z(sf, x, y), rot, 1.0