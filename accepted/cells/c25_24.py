"""c25_24 (Centre / Oborishte NW): the quiet NE corner along Дунав.

What the generic ground modules do not know about this cell:
  * the worn footpath the residents have trampled from the pavement on Дунав
    across the grass strip, past the two mapped trees towards the north;
  * the mulch rings the trees stand in;
  * two small tended flowerbeds in the grass pockets in front of the
    government building on Козлодуй (the map shows no flowerbed landuse,
    but every public building here has them);
  * the furniture the stop lacks: benches on the pavement and under the
    trees, steel bins by the path - "ул. Дунав" has a shelter but nowhere
    to sit.

Sizes in metres. Everything stays out of the traffic lanes and off the
buildings; heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box

# ---- sizes (metres)
PATH_W = 1.25             # worn footpath width
PATH_DZ = .09             # above the grass drape (.06), else the grass hides the path
TREE_R = 1.15             # mulch ring radius around a mapped tree
TREES = ((3350.6, 3381.7), (3348.7, 3380.9))       # the two mapped trees on the strip
KERB_H = .16              # low kerb around the flowerbeds
SOIL_DZ = .10             # bed soil above the terrain
BUSH = ("#556547", "#5e6e4a", "#66754e", "#516247")     # trimmed shrub greens, one shade off each other

# the trampled line: pavement -> between the trees -> off into the grass
PATH_A = ((3345.6, 3377.4), (3347.8, 3379.6), (3350.6, 3381.7), (3352.6, 3384.6), (3354.6, 3388.4))
# a second shortcut from the pavement near the stop towards the grass
PATH_B = ((3356.0, 3379.6), (3358.4, 3382.2), (3360.6, 3385.4))
# flowerbed pockets in the grass in front of the government building (rectangles;
# each is clipped to the mapped grass so nothing spills onto the pavement)
BEDS = ((3273.3, 3362.4, 3278.6, 3365.6), (3290.8, 3365.6, 3296.2, 3368.6))


def _bush(m, x, y, z, rad, h, color):
    """A low squashed dome: a trimmed shrub, seen the same from every side."""
    m.revolve("plastic", [(0, 0), (rad * .78, h * .5), (rad, h * .82), (rad * .5, h), (0, h * 1.02)],
              (x, y, z), sides=6, color=color)


def build(cell, m, lod):
    S = surfaces(cell)
    grass = S.get("grass")
    if grass is None or grass.is_empty: return
    hard = unary_union([S[k] for k in ("carriageway", "tram_bed", "pavement", "path_paved", "building") if k in S and not S[k].is_empty])
    r = rng(cell, "streetscape")

    # ---- worn paths + tree rings, one soil drape
    worn = LineString(PATH_A).buffer(PATH_W / 2, cap_style=2, join_style=2)
    worn = unary_union([worn, LineString(PATH_B).buffer(PATH_W / 2, cap_style=2, join_style=2)]
                       + [Point(t).buffer(TREE_R) for t in TREES])
    worn = worn.intersection(grass.union(S.get("yard") if "yard" in S else grass)).difference(hard)
    worn = worn.intersection(cell_box(cell))
    if not worn.is_empty and worn.area > 2:
        m.drape("soil", worn, PATH_DZ, 2, "#e9e7e3")   # pale tint: dry trampled earth, not fresh dirt

    # ---- small tended flowerbeds in front of the government building
    for x0, y0, x1, y1 in BEDS:
        g = sbox(x0, y0, x1, y1).intersection(grass).intersection(cell_box(cell))
        if g.is_empty or g.geom_type != "Polygon" or g.area < 3: continue
        m.drape("soil", g, SOIL_DZ, 2)
        if lod: continue
        ring = list(g.exterior.coords)
        m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)], ring, closed=True,
                z=lambda xs, ys: ground(xs, ys), caps=False)
        inner = g.buffer(-.35)
        if inner.is_empty: continue
        bx0, by0, bx1, by1 = inner.bounds
        step = .62                                             # a trimmed row of small round shrubs
        for gx in np.arange(bx0 + .3, bx1, step):
            for gy in np.arange(by0 + .3, by1, step):
                cx, cy = gx + r.uniform(-.08, .08), gy + r.uniform(-.08, .08)
                if not inner.contains(Point(cx, cy)): continue
                _bush(m, cx, cy, ground(cx, cy) + SOIL_DZ, r.uniform(.17, .23), r.uniform(.17, .25), r.choice(BUSH))


# ===============================================================================
#  furniture this stop is missing
# ===============================================================================
# name, x, y, rotation (deg, +x = the way a sitter looks), class it may stand on
_SEATS = (
    ("furniture/bench_iron",      3344.2, 3377.0, 258.0, ("pavement",)),
    ("furniture/bench_iron",      3348.1, 3378.7, 262.0, ("pavement",)),
    ("furniture/bench_iron",      3352.3, 3380.1, 258.0, ("pavement",)),
    ("furniture/bench_iron_flat", 3347.3, 3382.7, 150.0, ("grass",)),      # by the trees, looks down the path
    ("furniture/bench_iron",      3353.6, 3385.7, 215.0, ("grass",)),      # at the bend of the footpath
)
_BINS = (
    ("furniture/bin_steel", 3349.6, 3378.0, ("pavement",)),
    ("furniture/bin_steel", 3353.1, 3386.3, ("grass",)),
    ("furniture/bin_steel", 3355.6, 3379.6, ("pavement",)),   # by the second shortcut, near the stop
)


def place(cell):
    S = surfaces(cell)
    def cls(x, y):
        for k, g in S.items():
            if not g.is_empty and shapely.contains(g, Point(x, y)): return k
        return ""
    for name, x, y, rot, ok in _SEATS:
        c = cls(x, y)
        if c not in ok: continue
        yield name, x, y, ground(x, y) + (.13 if c == "pavement" else .02), rot, 1.0
    for name, x, y, ok in _BINS:
        c = cls(x, y)
        if c not in ok: continue
        yield name, x, y, ground(x, y) + (.13 if c == "pavement" else .02), 0.0, 1.0