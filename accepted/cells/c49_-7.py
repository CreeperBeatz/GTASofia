"""Mladost 1A: the low research-lab and office campus among the trees (c49_-7).
The park gets the worn footpaths between the institutes, benches and bins where
people sit, picnic tables by the canteen and bike racks at the doors."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .04, "parking": .0, "bare": .04}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def _open(sf, x, y):
    c = _cls(sf, x, y)
    return c is not None and c not in _BLOCK and not R.in_lane(x, y, .3)


def _z(x, y, sf):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), .05)


def _trail(m, pts, w=2.2):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=2, join_style=2),
            .10, 2, "#c8c3b9")


def build(cell, m, lod):
    if lod:
        return
    _trail(m, [(8060, -2962), (8080, -2957), (8100, -2955)])
    _trail(m, [(8100, -2955), (8118, -2947), (8130, -2941)], 2.0)
    _trail(m, [(8060, -2962), (8040, -2955), (8022, -2947)], 2.0)
    _trail(m, [(8022, -2947), (8015, -2925), (8012, -2900)], 1.8)
    _trail(m, [(8100, -2862), (8108, -2868), (8118, -2862)], 1.8)


def place(cell):
    sf = surfaces(cell)
    out = [
        ("furniture/bench", 8078.0, -2957.0, 270, 1.0),
        ("furniture/bin_steel", 8079.5, -2956.0, 0, 1.0),
        ("furniture/bench", 8126.0, -2943.0, 315, 1.0),
        ("furniture/bin_steel", 8127.0, -2941.5, 0, 1.0),
        ("furniture/picnic_table", 8121.0, -2946.0, 20, 1.0),
        ("furniture/bench", 8106.0, -2864.0, 270, 1.0),
        ("furniture/bin_steel", 8107.2, -2863.0, 0, 1.0),
        ("furniture/bench", 8018.0, -2884.0, 0, 1.0),
        ("furniture/bike_rack", 8084.0, -2953.0, 0, 1.0),
        ("furniture/bike_rack", 8106.0, -2861.0, 0, 1.0),
    ]
    for nm, x, y, rot, k in out:
        if _open(sf, x, y):
            yield nm, x, y, _z(x, y, sf), rot, k