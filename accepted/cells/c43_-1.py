"""c43_-1 — blk.28А/27 towers, the 8-floor slab of blk.28, the school and the
kindergarten block. What the place needs: a worn path across the school yard,
a link to the playground, laundry lines in the slab's south courtyard, and the
bins / benches / bike racks that the map data does not carry.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_LAUNDRY = ("#c8c2b4", "#7a8894", "#a8b0bc", "#b48f7a", "#8d9a7c", "#d0cdc4")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.covers(p):
            return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", .0)


def _path(m, cb, pts, w, mat="soil", dz=.09, step=2):
    g = LineString(pts).buffer(w / 2).intersection(cb)
    if g.is_empty:
        return
    m.drape(mat, g, dz=dz, step=step)


def _clothesline(m, x, y, ang, ln=7.0, h=1.9):
    """two steel posts, a wire and a few hung sheets; ang = line direction deg"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ax, ay = x - ca * ln / 2, y - sa * ln / 2
    bx, by = x + ca * ln / 2, y + sa * ln / 2
    r = rng(x, y, "laundry")
    for px, py in ((ax, ay), (bx, by)):
        gz = ground(px, py)
        m.tube("metal_dark", [(px, py, gz - .05), (px, py, gz + h)], .035, 6, "#8b8f93")
    m.tube("metal_dark", [(ax, ay, ground(ax, ay) + h), (bx, by, ground(bx, by) + h)],
           .012, 4, "#a9adad")
    n = r.randint(2, 4)
    for i in range(n):
        t = (i + 1) / (n + 1)
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        gz = ground(px, py)
        w, hg = r.uniform(.7, 1.1), r.uniform(.9, 1.3)
        m.quad("fabric",
               (px - ca * w / 2, py - sa * w / 2, gz + h - .04),
               (px + ca * w / 2, py + sa * w / 2, gz + h - .04),
               (px + ca * w / 2, py + sa * w / 2, gz + h - .04 - hg),
               (px - ca * w / 2, py - sa * w / 2, gz + h - .04 - hg),
               color=r.choice(_LAUNDRY))


def build(cell, m, lod):
    if lod >= 2:
        return
    sf = surfaces(cell)
    cb = cell_box(cell)

    # school yard: worn path from the footway corner to the school door side
    _path(m, cb, [(6862, -1730), (6880, -1716), (6900, -1702), (6904, -1694)], 2.5)
    # short link from the footway to the playground gate
    _path(m, cb, [(6840, -1741), (6852, -1746)], 2.0)
    # laundry in the slab's south courtyard, parallel to the facade
    _clothesline(m, 6905, -1745, -44, 8.0)
    _clothesline(m, 6888, -1728, -44, 6.0)
    _clothesline(m, 6870, -1708, -44, 7.0)


def place(cell):
    sf = surfaces(cell)
    items = [
        ("bench", 6862, -1730, 45, 1.0),     # school yard, facing the building
        ("bench", 6870, -1708, 45, 1.0),
        ("bin_steel", 6890, -1706, 0, 1.0),
        ("bench", 6848, -1747, 0, 1.0),      # playground edge, facing the sand
        ("bin_steel", 6852, -1741, 0, 1.0),
        ("bin_steel", 6810, -1674, 0, 1.0),  # 28А entry group
        ("bike_rack", 6820, -1670, 135, 1.0),
    ]
    for name, x, y, rot, sc in items:
        if RO.in_lane(x, y) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/" + name, x, y, _z(sf, x, y), rot, sc