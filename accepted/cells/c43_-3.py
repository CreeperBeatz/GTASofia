"""Cell c43_-3 — бл. 17 / 17А / 181, the garage colony and the polyclinic.

The mapped layer has the blocks, the service roads and a few dirt trails;
the everyday layer is missing: worn stubs from each бл. 17 staircase to the
pavement, a dirt link from the courtyard round to the west trail, car ruts
between the garage rows, worn stubs to the polyclinic and to the two old
houses on Сливенски, plus the shrubs / benches / bins where people linger.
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
    # бл. 17 staircases -> pavement (short stubs across the grass strip)
    ([(6991.8, -2121.6), (6992.6, -2118.0), (6993.1, -2116.8)], 0.8),
    ([(6975.5, -2114.6), (6976.2, -2111.6), (6976.8, -2109.8)], 0.8),
    ([(6956.9, -2109.5), (6957.6, -2106.6), (6958.2, -2104.7)], 0.8),
    # courtyard round to the west trail (павement stub at 6934..6943, -2123..-2115)
    ([(6956.9, -2109.5), (6948.0, -2112.0), (6941.0, -2117.0), (6935.0, -2120.0)], 0.9),
    ([(6956.9, -2109.5), (6966.0, -2108.5), (6975.5, -2112.0)], 0.7),
    # polyclinic: service road -> south-west facade, and on to the mapped benches
    ([(6884.0, -2102.0), (6888.0, -2094.0), (6892.0, -2086.0), (6894.5, -2078.5)], 0.9),
    ([(6920.0, -2095.0), (6932.0, -2100.0), (6944.0, -2105.0)], 0.8),
    # the two old houses on Сливенски: pavement -> door
    ([(6826.2, -2166.0), (6826.2, -2160.0), (6826.2, -2157.0)], 0.7),
    ([(6807.0, -2164.0), (6807.0, -2158.0), (6807.0, -2155.0)], 0.7),
    # car ruts between the garage rows
    ([(6860.0, -2158.0), (6870.0, -2150.0), (6880.0, -2143.0)], 0.8),
    ([(6850.0, -2120.0), (6862.0, -2116.0), (6874.0, -2110.0)], 0.8),
    ([(6856.0, -2162.0), (6866.0, -2156.0), (6876.0, -2150.0)], 0.7),
]

# place(): (name, x, y, rot, scale)
PROPS = [
    ("trees/shrub", 6960.0, -2107.0, 0, 1.0),
    ("trees/shrub", 6970.0, -2106.0, 0, 0.9),
    ("trees/shrub", 6984.0, -2109.0, 0, 1.0),
    ("trees/shrub_b", 6994.0, -2116.0, 0, 1.0),
    ("trees/shrub", 6890.0, -2084.0, 0, 1.0),
    ("trees/shrub", 6898.0, -2082.0, 0, 0.9),
    ("trees/shrub", 6826.0, -2157.5, 0, 0.9),
    ("trees/shrub", 6807.5, -2155.5, 0, 0.9),
    ("furniture/bench", 6966.0, -2107.5, 90, 0.95),
    ("furniture/bench", 6946.0, -2107.0, 90, 0.95),
    ("furniture/bin_steel", 6968.0, -2107.0, 0, 1.0),
    ("furniture/bin_steel", 6894.0, -2082.0, 0, 1.0),
    ("furniture/bike_rack", 6896.0, -2080.0, 90, 1.0),
    ("furniture/bike_rack", 6970.0, -2105.0, 90, 1.0),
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
    r = rng(cell, "courtyards")
    base = unary_union([sf[k] for k in ("yard", "grass") if sf.get(k) is not None and not sf[k].is_empty])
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