"""c02_41 Obelya 1, north quarter: the big courtyard between бл.120 and the 112-114.

The paved footways are already there from the ground module; what the courtyard
misses is the dirt layer of daily use: a worn link from the bus stop round the
corner of бл.120 to its staircases and the two convenience stores, a bench or
two where the shade falls (playground edge, under the trees by бл.114), and a
little paved terrace with picnic tables at the cafe door on the north-west
face. The construction site and the playground keep their own ground.
"""
import math

import shapely
from ks import D, ground, surfaces

SOIL = "#c6b193"   # warm tint: multiply over the soil texture so it reads as worn dirt, not concrete
PATH_W = 2.2
BENCH = [                # x, y, rotation (deg, +x = where the sitter looks)
    (-1345.0, 6731.0, 45),    # south edge of the playground, looking in
    (-1365.0, 6752.0, 0),     # west of the playground, by the footway
    (-1331.0, 6665.0, 0),     # between the bus stop and the cafe corner
    (-1324.5, 6700.5, 141),   # by the cafe terrace, looking north-west
]
PATHS = [
    [(-1327, 6662), (-1330, 6668), (-1331, 6674)],                       # bus stop -> blk 120 SW end
    [(-1331, 6676), (-1330, 6684), (-1327, 6692), (-1324, 6699), (-1318, 6706)],  # round the corner, NW doors
    [(-1318, 6706), (-1308, 6716), (-1298, 6726)],                       # on to the NE store
    [(-1364, 6733), (-1356, 6735), (-1348, 6736)],                       # footway -> playground edge
]
TERRACE = [(-1322.3, 6695.2, 7.0, 3.0, 51.6)]   # x, y, along, across, angle — cafe terrace
TABLES = [(-1321.2, 6696.5, 141), (-1323.4, 6693.9, -39)]  # picnic tables on the terrace

_BLOCKED = ("building", "carriageway", "pavement", "path_paved", "path_unpaved",
            "parking", "pitch", "playground", "water")


def _free(sf, g):
    for k in _BLOCKED:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q)
    return g


def _pad(cx, cy, along, across, ang):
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
    m.drape("soil", _free(sf, shapely.union_all(lines)), 0.09, 2.0, color=SOIL)
    for cx, cy, a, b, ang in TERRACE:
        m.drape("paving", _free(sf, _pad(cx, cy, a, b, ang)), 0.13, 2.0)


def place(cell):
    for x, y, rot in BENCH:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y, rot in TABLES:
        yield "furniture/picnic_table", x, y, ground(x, y) + 0.13, rot, 1.0