"""Mladost 1A: blk 538-539, the shop block on Анна Ахматова and the garage
co-operative yards (c49_-8). The garages get their worn service trails, the yard
between the rows gets the parked cars people leave there, benches and bins at the
shop front and a row of bollards at the car park entrance."""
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


def _trail(m, pts, w=2.5):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=2, join_style=2),
            .10, 2, "#c6c1b7")


def build(cell, m, lod):
    if lod:
        return
    # service trails: shop front -> yard -> between the garage rows -> guard house
    _trail(m, [(8040, -3120), (8032, -3100), (8025, -3082), (8022, -3065)])
    _trail(m, [(8022, -3065), (8045, -3060), (8062, -3048), (8082, -3057), (8102, -3068)])
    _trail(m, [(8082, -3057), (8110, -3055), (8140, -3058), (8160, -3050)])
    _trail(m, [(8045, -3060), (8052, -3042), (8054, -3030)], 2.0)
    _trail(m, [(8102, -3068), (8120, -3090), (8140, -3098)], 2.0)
    # worn aprons where the garage row actually gets used: at the foot of the
    # yard-side long wall and in front of the shutter doors on the end wall
    _trail(m, [(8133.9, -3061.7), (8167.5, -3098.8)], 2.6)
    _trail(m, [(8157.3, -3110.5), (8168.3, -3101.5)], 4.0)


def place(cell):
    sf = surfaces(cell)
    out = [
        # shop front: benches and bins on the pavement side
        ("furniture/bench", 8024.0, -3078.0, 90, 1.0),
        ("furniture/bin_steel", 8025.5, -3076.8, 0, 1.0),
        ("furniture/bench", 8046.0, -3058.5, 0, 1.0),
        ("furniture/bin_steel", 8047.5, -3057.5, 0, 1.0),
        ("furniture/bench", 8030.0, -3095.0, 45, 1.0),
        # cars left in the yard between the garage rows
        ("vehicles/punto", 8090.0, -3052.0, 90, 1.0),
        ("vehicles/hatch", 8103.0, -3053.0, 90, 1.0),
        ("vehicles/logan", 8126.0, -3056.0, 90, 1.0),
        ("vehicles/wagon", 8150.0, -3055.0, 90, 1.0),
        ("vehicles/ducato", 8115.0, -3062.0, 90, 1.0),
        # a car left at the shutter doors
        ("vehicles/hatch", 8160.0, -3104.0, 135, 1.0),
        # bins by the garage rows
        ("furniture/container", 8078.0, -3054.0, 90, 1.0),
        ("furniture/container", 8148.0, -3052.0, 90, 1.0),
        # bollards at the car park entrance
        ("furniture/bollard", 8053.0, -3113.0, 0, 1.0),
        ("furniture/bollard", 8055.0, -3114.5, 0, 1.0),
        ("furniture/bollard", 8057.0, -3113.0, 0, 1.0),
    ]
    for nm, x, y, rot, k in out:
        if _open(sf, x, y):
            yield nm, x, y, _z(x, y, sf), rot, k