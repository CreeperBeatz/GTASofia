"""c02_40 Obelya 1, south-east quarter: the sports corner and the service strip.

Two artificial pitches on a dusty yard, a car repair and a car wash behind the
blvard, and a big open wood/scrub field with tractor tracks that must stay
open. So here the cell file only adds what a real courtyard wears in: a dirt
desire line from the bus stop to the pitch gate, gravel hardstands in front of
the repair shop and the car wash, and three benches. The field stays untouched.
"""
import math

import shapely
from ks import D, ground, surfaces

SOIL = "#c6b193"   # warm tint: multiply over the soil texture so it reads as worn dirt, not concrete
PATH_W = 2.2
BENCH = [                # x, y, rotation (deg, +x = where the sitter looks)
    (-1334.0, 6562.0, -41),   # pitch corner, looking at the game
    (-1337.0, 6584.0, -40),   # under the trees by the bus stop
    (-1284.0, 6549.0, -90),   # by the long shed, looking at the second pitch
]
PATHS = [
    [(-1343, 6573), (-1338, 6568), (-1333, 6563), (-1330, 6561)],   # bus stop -> pitch
    [(-1330, 6561), (-1326, 6566), (-1321, 6570)],                  # -> paved service road
    [(-1353, 6489), (-1349, 6497), (-1345, 6506), (-1344, 6515)],   # repair -> car wash
]
GRAVEL = [              # x, y, along, across, angle — hardstands at the two doors
    (-1354.7, 6489.1, 10.0, 4.0, 63.4),   # "Вики" car repair
    (-1346.5, 6520.5, 8.0, 5.0, 63.2),    # car wash
]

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
    for cx, cy, a, b, ang in GRAVEL:
        m.drape("gravel", _free(sf, _pad(cx, cy, a, b, ang)), 0.05, 2.0)


def place(cell):
    for x, y, rot in BENCH:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0