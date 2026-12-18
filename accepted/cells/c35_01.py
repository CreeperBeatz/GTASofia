"""c35_01 - Nikolai Haytov / Vasyl Kalchev / Sveti Pimen Zografski: the mixed
front row (8-fl modern + brick shops + two 3-fl ribbon offices), the petrol
canopy and the construction site. Cell layer: worn desire lines from the shop
doors to the kerb, worn courtyards between the blocks, the kindergarten yard
loop, and the benches / bins / bike racks the map data misses. Standalone."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ helpers
_C = {}


def _sf(cell):
    if cell not in _C:
        _C[cell] = surfaces(cell)
    return _C[cell]


def _uni(cell, classes):
    gs = [g for g in (_sf(cell).get(c) for c in classes) if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else shapely.GeometryCollection()


def _split(m, cell, g, mat="soil", hi=.10, lo=.045, color=None, step=2):
    """Drape a flat shape on top of whatever ground class lies under it:
    2 cm above yard/grass patches and aprons, 2 cm above mapped dirt paths,
    never on pavement or carriageway (those are clipped away)."""
    hi_g = g.intersection(_uni(cell, ("yard", "grass", "bare", "industrial", "wood")))
    if hi_g.area > .5:
        m.drape(mat, hi_g, hi, step, color)
    lo_g = g.intersection(_sf(cell).get("path_unpaved", shapely.GeometryCollection()))
    if lo_g.area > .5:
        m.drape(mat, lo_g, lo, step, color)


def worn(m, cell, pts, w=1.6, color=None):
    """A worn desire line: the dirt strip people actually walk."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cell_box(cell))
    if not g.is_empty:
        _split(m, cell, g, color=color)


def dirt(m, cell, cx, cy, rx, ry, ang=0.0, color=None):
    """One worn courtyard patch: a wavy ellipse of bare soil."""
    r = rng(cx, cy, "dirt")
    n = 10
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-.2, .2)
        k = r.uniform(.75, 1.15)
        u, v = math.cos(a) * rx * k, math.sin(a) * ry * k
        ca, sa = math.cos(ang), math.sin(ang)
        ring.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    g = Polygon(ring).intersection(cell_box(cell))
    if not g.is_empty:
        _split(m, cell, g, color=color)


_CLS = (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
        ("yard", .07), ("grass", .06), ("wood", .06), ("playground", .06),
        ("flowerbed", .06), ("bare", .06), ("industrial", .06), ("path_unpaved", .02))


def cls_z(cell, x, y):
    p = Point(x, y)
    for c, z in _CLS:
        g = _sf(cell).get(c)
        if g is not None and g.contains(p):
            return z
    return 0.0


def spot(cell, x, y):
    """(x, y, z) for a placed object: pushed out of traffic lanes, stood on its ground."""
    if R.in_lane(x, y, .25):
        q = R.push_out(x, y, .55)
        if q is None:
            return None
        x, y = q
    return x, y, float(ground(x, y)) + cls_z(cell, x, y)


# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    r = rng(cell, "worn")
    step = 6 if lod else 2
    # shop doors -> kerb, courtyards between the blocks, kindergarten, site gate
    for _item in (
            ((5343, -1359), (5348, -1365), (5352, -1371), 1.6),   # Haytov 36 -> service road
            ((5299, -1343), (5292, -1334), (5285, -1328), 1.5),   # Kalchev 2A -> courtyard
            ((5276, -1310), (5270, -1304), (5266, -1298), 1.4),   # Kalchev 2B -> Pimen 3
            ((5243, -1332), (5252, -1324), (5262, -1314), (5269, -1303), 1.6),  # kindergarten loop
            ((5232, -1316), (5240, -1324), 1.4),                  # kindergarten -> Haytov 32
            ((5307, -1230), (5305, -1221), (5299, -1213), 2.0),   # construction gate
            ((5366, -1293), (5370, -1300), (5376, -1304), 1.6),   # Haytov 25 -> petrol forecourt
            ((5229, -1278), (5230, -1282), 1.6),                  # Pimen 4-2 front
            ((5262, -1272), (5262, -1276), (5262, -1280), 1.5),   # Pimen 4-1 front
            ((5322, -1300), (5328, -1303), (5332, -1306), 1.5),   # Haytov 32 -> Haytov street
    ):
        pts, w = _item[:-1], _item[-1]
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cell_box(cell))
        if not g.is_empty:
            _split(m, cell, g, step=step, color="#8a7a63" if r.random() < .4 else None)
    for cx, cy, rx, ry in ((5285, -1343, 4.0, 3.0), (5316, -1302, 5.0, 4.0),
                           (5262, -1292, 4.0, 3.0), (5300, -1245, 6.0, 4.0),
                           (5250, -1345, 5.0, 4.0)):
        dirt(m, cell, cx, cy, rx, ry, r.uniform(0, 3.14), color="#8d7c66" if r.random() < .5 else None)


def place(cell):
    z = lambda x, y: spot(cell, x, y)
    out = []
    for x, y, rot in ((5348, -1364, 300), (5332, -1305, 270), (5276, -1304, 200), (5230, -1281, 90)):
        q = z(x, y)
        if q:
            out.append(("furniture/bench", q[0], q[1], q[2], rot, 1.0))
    for x, y in ((5344, -1360), (5322, -1300), (5252, -1322), (5300, -1214), (5350, -1296)):
        q = z(x, y)
        if q:
            out.append(("furniture/bin_steel", q[0], q[1], q[2], 0, 1.0))
    for x, y, rot in ((5305, -1226, 90), (5229, -1281, 90), (5241, -1236, 0)):
        q = z(x, y)
        if q:
            out.append(("furniture/bike_rack", q[0], q[1], q[2], rot, 1.0))
    return out