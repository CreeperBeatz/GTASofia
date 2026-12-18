"""c13_-3 — Manastirski livadi north-east, east part: blocks 112/113 (six-floor, huge
L-shaped) on Loui Air, the renovated 17fl tower Todor Kableshkov 114, the 1980s co-op
rows on Charles Chaplin / Major Pavel Pavlov, old village houses and the garage row.

build(): worn dirt paths in the block 112/113 courtyard, along the Loui Air shop front
and on the garage-row apron; the ground modules already lay the parking and the grass.
place(): the benches and bins the map data does not have (it carries none here), at the
tower entrance, the block 113 courtyard and the Loui Air row.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

# worn paths: centre lines across open ground, width in m (clipped to what is not paved)
PATHS = [
    ([(852, -2078), (860, -2070), (868, -2062)], 2.0),              # block 113 courtyard
    ([(841, -2180), (848, -2168), (854, -2157)], 1.8),              # Loui Air 79 shop front
    ([(921, -2140), (922, -2130), (923, -2118)], 2.5),             # garage-row apron (east side)
    ([(930, -2102), (938, -2094), (944, -2086)], 1.6),              # between 113 and Pavlov row
    ([(876, -2044), (882, -2036), (886, -2028)], 1.6),              # tower 114 stair door to the yard
]
TINT = ["#cfc4ae", "#c6b99f", "#d0c6b2"]
PATH_DZ = .10          # 4 cm above grass (0.06), 2 cm above the terrain apron (0.08)


def _open(cell):
    s = surfaces(cell)
    gs = [s[k] for k in ("grass", "yard", "bare", "path_unpaved")
          if s.get(k) is not None and not s.get(k).is_empty]
    return unary_union(gs) if gs else None


def _z(cell, x, y):
    """Prop standing height: +13 cm on pavement, +6 cm on grass, 0 on bare ground."""
    s = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("path_unpaved", .02), ("parking", .0), ("bare", .0),
                  ("grass", .06), ("yard", .06), ("playground", .06), ("wood", .06)):
        g = s.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + .06


def build(cell, m, lod):
    r = rng(cell, "wear")
    free = _open(cell)
    if free is None:
        return
    cb = cell_box(cell).buffer(1.0)
    step = 2 if lod == 0 else 4
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
        g = g.intersection(free).intersection(cb)
        if g.is_empty or g.area < 1.0:
            continue
        m.drape("soil", g, PATH_DZ, step, r.choice(TINT))


def place(cell):
    # benches the map does not carry: tower door, block 113 yard, Loui Air row, garage apron
    for x, y, rot in ((884, -2044, 240), (862, -2066, 300), (836, -2140, 120), (903, -2144, 270), (934, -2096, 200)):
        yield "furniture/bench", x, y, _z(cell, x, y), rot, 1.0
    for x, y in ((870, -2060), (900, -2142)):
        yield "furniture/bin_steel", x, y, _z(cell, x, y), rng(x, y, "bin").uniform(0, 360), 1.0