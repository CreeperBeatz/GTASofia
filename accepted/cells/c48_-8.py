"""Mladost 1A blk 521-528 / 536-537, school and kindergarten (c48_-8).

What the generic modules leave empty: the courtyards between the slabs get the worn
gravel trails residents actually walk, benches and bins by the entrances, a fenced
playground with a sand box by the kindergarten, and small swing sets in the court.
"""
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


# fenced playground by the kindergarten, gate gap on the east side
FR = (7869.0, -3122.0, 7885.0, -3108.0)


def _fence(m):
    x0, y0, x1, y1 = FR
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        n = max(1, round(math.dist(p, q) / 2.2))
        for k in range(n):
            a = (p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n)
            b = (p[0] + (q[0] - p[0]) * (k + 1) / n, p[1] + (q[1] - p[1]) * (k + 1) / n)
            if i == 1 and -3117.5 < (a[1] + b[1]) / 2 < -3111.5:
                continue                                    # the gate
            z = float(ground(*a)) + .06
            m.tube("metal_dark", [(a[0], a[1], z), (a[0], a[1], z + 1.15)], .035, 4)
            # rails as flat bars so the fence reads as railing, not lone posts
            L = math.dist(a, b)
            rot = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            for h, th in ((.55, .05), (1.10, .07)):
                m.box("metal_dark", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + h),
                      (L, .03, th), rot)


def _sandbox(m, x, y):
    m.drape("sand", shapely.box(x - 1.6, y - 1.6, x + 1.6, y + 1.6), .10, 2, "#d8d5cd")
    e = [((x - 1.6, y - 1.6), (x + 1.6, y - 1.6)), ((x + 1.6, y - 1.6), (x + 1.6, y + 1.6)),
         ((x + 1.6, y + 1.6), (x - 1.6, y + 1.6)), ((x - 1.6, y + 1.6), (x - 1.6, y - 1.6))]
    for (p, q) in e:
        cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        m.box("wood", (cx, cy, float(ground(cx, cy)) + .17),
              (math.dist(p, q), .10, .22), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))


def build(cell, m, lod):
    if lod:
        return
    # worn trails between the slabs, the kindergarten and the school
    _trail(m, [(7880, -3125), (7893, -3102), (7902, -3082), (7912, -3068), (7922, -3060)])
    _trail(m, [(7902, -3082), (7905, -3048)], 1.8)
    _trail(m, [(7877, -3113), (7858, -3096), (7843, -3078)], 1.8)
    _trail(m, [(7922, -3060), (7938, -3071), (7949, -3078)], 2.0)
    _trail(m, [(7984, -3176), (7979, -3190)], 1.8)
    _fence(m)
    _sandbox(m, 7877.5, -3113.5)


def place(cell):
    sf = surfaces(cell)
    out = [
        # kindergarten playground set (small, inside the fence)
        ("furniture/swing", 7873.5, -3116.0, 90, .82),
        ("furniture/slide", 7879.5, -3112.0, 200, .82),
        ("furniture/seesaw", 7876.0, -3119.0, 10, .82),
        # small set in the court between 521 and the kindergarten
        ("furniture/swing", 7904.0, -3045.0, 135, 1.0),
        ("furniture/slide", 7907.5, -3048.5, 315, 1.0),
        # benches by the trails and entrances, bins beside them
        ("furniture/bench", 7918.5, -3062.5, 180, 1.0),
        ("furniture/bin_steel", 7920.0, -3061.0, 0, 1.0),
        ("furniture/bench", 7901.0, -3081.5, 90, 1.0),
        ("furniture/bin_steel", 7902.5, -3080.0, 0, 1.0),
        ("furniture/bench", 7887.0, -3114.5, 265, 1.0),   # by the gate, outside the fence
        ("furniture/bench", 7948.0, -3077.5, 0, 1.0),
        ("furniture/bin_steel", 7949.5, -3076.5, 0, 1.0),
        ("furniture/bench", 7983.0, -3177.0, 90, 1.0),
        ("furniture/bench", 7852.0, -3082.0, 0, 1.0),
        # waste containers on the service side of the blocks
        ("furniture/container", 7944.0, -3073.0, 45, 1.0),
        ("furniture/container", 7856.0, -3087.0, 135, 1.0),
        # bike racks at the school and kindergarten
        ("furniture/bike_rack", 7985.0, -3183.0, 90, 1.0),
        ("furniture/bike_rack", 7860.0, -3070.0, 0, 1.0),
    ]
    for nm, x, y, rot, k in out:
        if _open(sf, x, y):
            yield nm, x, y, _z(x, y, sf), rot, k