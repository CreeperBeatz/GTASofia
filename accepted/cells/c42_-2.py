"""Cell c42_-2 — the forest edge: four park pavilions and the through trail.

The map has the wood, the trail and a service road loop; what is missing is
the step between them: worn dirt links from the road to each pavilion door
and along the row, a rest point on the trail where people stop (bench, bin,
trail board, picnic table), and the shrubs planted at the pavilion corners.
Nothing here touches a traffic lane or stands inside a building.
"""
import math

import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from ks import D, ground, rng, roads, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt: yard sits at 0.06, so 3 cm clear
PATH_W = 1.2

# worn paths: (points, width multiplier)
PATHS = [
    # service road -> retail pavilion -> east service building
    ([(6770.0, -1892.0), (6777.0, -1897.0), (6781.0, -1900.0), (6786.0, -1890.0), (6790.0, -1879.0)], 0.9),
    # along the row: east -> middle -> west pavilion
    ([(6790.0, -1879.0), (6782.0, -1875.0), (6774.0, -1874.6), (6764.0, -1874.8), (6752.0, -1875.2), (6745.0, -1878.0)], 0.9),
    # west pavilion -> back towards the road bend
    ([(6745.0, -1878.0), (6742.0, -1883.0), (6740.0, -1888.0)], 0.8),
    # trail rest point spur off the through trail
    ([(6653.0, -1884.0), (6650.0, -1882.0), (6648.0, -1880.0)], 0.7),
]

# place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 6650.5, -1881.5, 30, 0.95),
    ("furniture/bench", 6648.5, -1879.5, 210, 0.95),
    ("furniture/bench", 6779.0, -1898.0, 225, 0.95),
    ("furniture/bin_steel", 6652.0, -1883.5, 0, 1.0),
    ("furniture/bin_steel", 6778.0, -1896.0, 0, 1.0),
    ("furniture/info_board", 6649.0, -1883.0, 30, 1.0),
    ("furniture/picnic_table", 6652.0, -1880.0, 20, 1.0),
    ("trees/shrub", 6776.0, -1904.0, 0, 1.0),
    ("trees/shrub", 6786.0, -1904.0, 0, 0.9),
    ("trees/shrub_b", 6770.0, -1872.0, 0, 1.0),
    ("trees/shrub", 6792.0, -1876.0, 0, 1.0),
    ("trees/shrub", 6745.0, -1873.0, 0, 0.9),
    ("trees/shrub", 6655.0, -1886.0, 0, 1.0),
]

_ZDZ = (("pavement", .13), ("path_paved", .13), ("steps", .13),
        ("yard", .06), ("grass", .06), ("wood", .06), ("path_unpaved", .02))


def _sf_ok(sf, x, y, rad):
    """A disc that stays out of buildings, lanes, parking, steps and water."""
    p = Point(x, y)
    for k in ("building", "carriageway", "parking", "water", "steps"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _on_ground(sf, x, y):
    for k, _ in _ZDZ:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return True
    return False


def _z(sf, x, y):
    z = ground(x, y)
    for k, dz in _ZDZ:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return z + dz
    return z


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "forest")
    base = unary_union([sf[k] for k in ("yard", "grass", "wood") if sf.get(k) is not None and not sf[k].is_empty])
    cut = unary_union([sf[k] for k in ("building", "pavement", "path_paved", "steps",
                                       "carriageway", "parking", "water")
                       if sf.get(k) is not None and not sf[k].is_empty])
    base = base.difference(cut)

    for pts, wm in PATHS:
        worn = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2).intersection(base)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.55 else "soil"
        tint = "#c9c2b4" if mat == "gravel" else "#b7a894"   # always muted: shadow makes raw soil read as a mud hole
        m.drape(mat, worn, PATH_DZ, 3 if lod == 0 else 8, tint)

    if lod:                       # lod 1: paths only
        return


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot, sc in PROPS:
        if not _sf_ok(sf, x, y, 0.45) or not _on_ground(sf, x, y):
            continue
        if roads.in_lane(x, y, 0.25):
            q = roads.push_out(x, y, 0.55)
            if q is None or math.dist(q, (x, y)) > 4:
                continue
            x, y = q
        if roads.prop_blocks_lane(name, x, y, rot, sc):
            continue
        yield name, x, y, _z(sf, x, y), rot, sc