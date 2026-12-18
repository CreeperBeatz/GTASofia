"""c01_40 Obelya 1, west quarter: courtyard life between the 1968-1996 blocks.

The blocks stand with their backs to the big roads, so what the courtyard misses
is a worn footpath network: dirt desire lines from the gate and the service road
to every staircase, round the playground, to the restaurant door. Plus a few
benches under the trees and a little terrace at Мерлини. Everything draped on
the terrain, nothing in the lanes, nothing invented (no metro: the stops here
are only named after one).
"""
import math

import shapely
from ks import D, ground, surfaces

SOIL = "#c6b193"   # warm tint: multiply over the soil texture so it reads as worn dirt, not concrete
PATH_W = 2.4          # worn desire-line width, m
BENCH = [             # x, y, rotation (deg, +x = where the sitter looks)
    (-1530.0, 6570.0, 90),    # south edge of the playground, facing in
    (-1527.0, 6586.0, 0),     # north-west of the playground, by the shed
    (-1534.0, 6529.0, 0),     # by the north staircases of бл.106
    (-1532.0, 6450.0, 0),     # by the gate, looking into the yard
    (-1472.0, 6543.0, 0),     # under the tree between бл.109 and the parking
    (-1441.0, 6424.0, 90),    # under the tree by the tower
]
TERRACE = [(-1455.6, 6598.4, 6.0, 2.6, 51)]               # x, y, along, across, angle — Мерлини's tables
TABLES = [(-1454.7, 6599.6, 141), (-1456.5, 6597.2, -39)]  # picnic tables on the terrace

# worn paths: gate -> blk 118 court, blk 106 staircases -> playground, branches to
# blk 109 doors and the service road, connector to the restaurant
PATHS = [
    [(-1529, 6449), (-1521, 6457), (-1511, 6466), (-1502, 6474), (-1494, 6484)],
    [(-1529, 6529), (-1527, 6545), (-1526, 6558), (-1525, 6571)],
    [(-1526, 6552), (-1512, 6549), (-1500, 6545), (-1492, 6542)],
    [(-1515, 6577), (-1508, 6577), (-1496, 6574), (-1488, 6572)],
    [(-1496, 6574), (-1495, 6562), (-1495, 6553)],
    [(-1455, 6597), (-1459, 6591), (-1461, 6586)],
]

_BLOCKED = ("building", "carriageway", "pavement", "path_paved", "path_unpaved",
            "parking", "pitch", "playground", "water")


def _free(sf, g):
    """keep the dirt off asphalt, paving, parking and building footprints"""
    for k in _BLOCKED:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q)
    return g


def _pad(cx, cy, along, across, ang):
    """rectangle pad on the ground, ang = direction of the long side"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = [(cx + u * ca - v * sa, cy + u * sa + v * ca)
           for u, v in ((-along / 2, -across / 2), (along / 2, -across / 2),
                        (along / 2, across / 2), (-along / 2, across / 2))]
    return shapely.Polygon(pts)


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    lines = [shapely.LineString(p).buffer(PATH_W / 2, cap_style=2, join_style=2) for p in PATHS]
    dirt = shapely.union_all(lines)
    m.drape("soil", _free(sf, dirt), 0.09, 2.0, color=SOIL)
    # little paved terrace in front of the restaurant
    for cx, cy, a, b, ang in TERRACE:
        m.drape("paving", _free(sf, _pad(cx, cy, a, b, ang)), 0.13, 2.0)


def place(cell):
    for x, y, rot in BENCH:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y, rot in TABLES:
        yield "furniture/picnic_table", x, y, ground(x, y) + 0.13, rot, 1.0