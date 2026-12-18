"""c13_-2 — Todor Kableshkov / Deyan Belishki: three 1968-70 tower slabs (Gotse Delchev 4-6),
a 2003-05 row of 7-8 storey blocks, the Dar supermarket and a kindergarten.

build(): worn dirt paths where people cut across the courtyards (the mapped pavements
stop at the kerb), nothing else - the ground modules already lay grass, parking and
the playground.
place(): the few benches and bins the map data does not have, at the tower entrances
and along the Deyan Belishki row.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

# worn paths: centre lines across open ground, width in m (clipped to what is not paved)
PATHS = [
    ([(912, -1938), (925, -1930), (938, -1922)], 2.0),      # betweenGotse Delchev 6 and 5
    ([(846, -1812), (852, -1817), (858, -1822)], 1.8),      # kindergarten front gate
    ([(960, -1862), (954, -1870), (949, -1878)], 2.2),      # Dar supermarket forecourt
    ([(830, -1926), (840, -1928), (850, -1926)], 1.6),      # T. Kableshkov 24 shop front
    ([(935, -1902), (930, -1890), (926, -1878)], 1.6),      # tower 5 stair door to the yard
]
TINT = ["#cfc4ae", "#c6b99f", "#d0c6b2"]
PATH_DZ = .10          # 4 cm above grass (0.06), 2 cm above the terrain apron (0.08)


def _open(cell):
    s = surfaces(cell)
    gs = [s[k] for k in ("grass", "yard", "bare", "path_unpaved", "playground")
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
    # benches and bins the map does not carry: tower doors and the Belishki row
    for x, y, rot in ((925, -1925, 200), (930, -1900, 90), (955, -1816, 180), (928, -1824, 270)):
        yield "furniture/bench", x, y, _z(cell, x, y), rot, 1.0
    for x, y in ((948, -1912), (930, -1826)):
        yield "furniture/bin_steel", x, y, _z(cell, x, y), rng(x, y, "bin").uniform(0, 360), 1.0