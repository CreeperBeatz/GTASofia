"""c18_21 (Centre / Vazrazhdane): Пиротска, Опълченска, Средна гора, Странджа.

Street details the map data does not carry:
  * concrete tree collars in the grass strip west of Опълченска (y 2695-2795),
  * benches under those trees, facing the road,
  * a bike rack and a post box where people actually wait (school gate, bus stop),
  * two low concrete planters with soil, by the tram-stop pavement.
Everything is verified at runtime against the real surfaces and traffic lanes.
"""
import math
import shapely
from ks import ground, rng
from ks.data import D, surfaces
from ks import roads as R

_BAD = ("building", "carriageway", "tram_bed", "pitch", "water")
_PAV = ("pavement", "path_paved", "steps")


def _cls(x, y, sf):
    """surface class at (x, y) or None; refuses places props must not stand."""
    if R.in_lane(x, y, .25):
        return None
    pt = shapely.Point(x, y)
    for k in _BAD:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt):
            return None
    for k in _PAV:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt):
            return k
    return "grass"


def _z(x, y, k):
    return ground(x, y) + (.13 if k in _PAV else .02)


def _strip_trees():
    """the trees of the grass strip west of Опълченска (the street moves east to the north)"""
    return [p for p in D.points.get("tree", [])
            if p.get("cell") == "c18_21" and p["x"] < 1806.5 and 2694 < p["y"] < 2796]


def _east_trees():
    """the trees on the east pavement, in front of the renovated panel slab"""
    return [p for p in D.points.get("tree", [])
            if p.get("cell") == "c18_21" and 1824 < p["x"] < 1846 and 2694 < p["y"] < 2792]


def place(cell):
    sf = surfaces(cell)
    # ---- benches under the street trees, facing the road, a few of them
    n = 0
    for p in _strip_trees():                       # west strip: bench between trunk and kerb
        r = rng(round(p["x"], 1), round(p["y"], 1), "stripbench")
        if r.random() > .45 or n >= 4:
            continue
        x, y = p["x"] + 2.2, p["y"] + r.uniform(-.6, .6)
        k = _cls(x, y, sf)
        if k is None:
            continue
        n += 1
        yield "furniture/bench_iron", x, y, _z(x, y, k), r.uniform(-6, 6), r.uniform(.92, 1.05)
    for p in _east_trees():                        # east pavement: bench facing the road (west)
        r = rng(round(p["x"], 1), round(p["y"], 1), "eastbench")
        if r.random() > .5 or n >= 8:
            continue
        x, y = p["x"] - 1.9, p["y"] + r.uniform(-.6, .6)
        k = _cls(x, y, sf)
        if k is None:
            continue
        n += 1
        yield "furniture/bench_iron", x, y, _z(x, y, k), 180.0 + r.uniform(-8, 8), r.uniform(.92, 1.05)

    # ---- bike racks: the school gate on Пиротска, and the Опълченска bus stop
    for (x, y) in ((1909.5, 2616.5), (1912.0, 2616.0), (1834.5, 2677.0), (1834.0, 2680.0)):
        k = _cls(x, y, sf)
        if k:
            yield "furniture/bike_rack", x, y, _z(x, y, k), 0.0, 1.0
            break
    # ---- post box near the "храм Св. Николай Софийски" shelter (east pavement)
    for (x, y, rot) in ((1834.8, 2674.5, 90.0), (1834.5, 2672.0, 90.0)):
        k = _cls(x, y, sf)
        if k:
            yield "furniture/postbox", x, y, _z(x, y, k), rot, 1.0
            break


def build(cell, m, lod):
    sf = surfaces(cell)

    # ---- concrete collars around the strip trees + planters by the bus stop
    for p in _strip_trees():
        x, y = p["x"], p["y"]
        if R.in_lane(x, y, .1):
            continue
        r = rng(round(x, 1), round(y, 1), "collar")
        if r.random() < .3:                      # not every tree has one
            continue
        z = ground(x, y)
        ro, ri = .58 + .1 * r.random(), .30
        ring = [(x + ro * math.cos(a), y + ro * math.sin(a)) for a in [i * math.tau / 12 for i in range(12)]]
        hole = [(x + ri * math.cos(a), y + ri * math.sin(a)) for a in [i * math.tau / 12 for i in range(12)]]
        m.prism("concrete", ring, z - .04, z + .13, holes=[hole], color="#a9a49a")

    for (x, y, sx, sy, rot) in ((1833.6, 2678.6, 1.3, .55, 0.0), (1833.4, 2671.6, 1.3, .55, 0.0)):
        k = _cls(x, y, sf)
        if k is None:
            continue
        z = ground(x, y)
        ring = [(x + u, y + v) for u, v in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
        ring = [(x + (u - x) * math.cos(math.radians(rot)) - (v - y) * math.sin(math.radians(rot)),
                 y + (u - x) * math.sin(math.radians(rot)) + (v - y) * math.cos(math.radians(rot))) for u, v in ring]
        m.prism("concrete", ring, z, z + .42, top_mat="soil", color="#b1aba0")