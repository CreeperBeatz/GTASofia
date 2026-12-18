"""c-10_16: shop row on the service road, wild grove of 115 trees to the west,
two small houses at the grove edge. The generic modules leave the grove empty:
a worn path through it, benches under the trees, bins at the shops, cars
parked along the service road, a fenced yard and a clothes line at the house.
"""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng
from ks import roads as R

# worn path: grove edge -> into the grove (starts where the paved shop apron ends)
PATH = [(-3656, 1769), (-3665, 1764), (-3680, 1760), (-3695, 1762), (-3708, 1758), (-3720, 1752), (-3732, 1748)]
# soil texture is russet and a tint can only multiply it: a cool grey-blue tint
# keeps the worn path a quiet grey earth instead of a saturated brown ribbon
SOIL = "#b6c8d8"


def _free(x, y, pad=.4):
    if R.in_lane(x, y, pad): return False
    for b in D.buildings:
        if b.cell == "c-10_16" and b.poly().buffer(-.3).contains(Point(x, y)): return False
    return True


def _fence(m, pts, h=1.1, r=.035):
    """metal tube fence: posts every 2.5 m, two horizontal rails"""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L // 2.5))
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n; y = y0 + (y1 - y0) * k / n
            z = ground(x, y)
            m.tube("metal_dark", [(x, y, z), (x, y, z + h)], .04, 6)
        for hh in (.72, h - .08):
            m.tube("metal", [(x0, y0, ground(x0, y0) + hh), (x1, y1, ground(x1, y1) + hh)], r, 6)


def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "grove")
    # worn dirt path through the grove (grass is at +.06, path a hair above)
    m.drape("soil", LineString(PATH).buffer(.7, cap_style=2, join_style=2), .08, 3, SOIL)
    # small fenced garden of the shed-house at the grove edge (w167323457)
    _fence(m, [(-3752, 1763), (-3752, 1757), (-3728, 1757), (-3728, 1763)], 1.0)


def place(cell):
    out = []
    r = rng(cell, "place")
    # benches under the trees, facing the path
    for x, y, rot in [(-3712, 1756, 268), (-3661, 1767, 268), (-3698, 1764, 268)]:
        if _free(x, y, .4): out.append(("furniture/bench_iron", x, y, ground(x, y) + .06, rot + r.uniform(-3, 3), 1.0))
    # bins at the shop row and at the path start
    for x, y in [(-3630, 1776), (-3636, 1774), (-3628, 1782)]:
        if _free(x, y, .4): out.append(("furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0))
    # cars parked along the service road and the north road
    for name, x, y, rot in [
        ("vehicles/hatch", -3634, 1774, 4),
        ("vehicles/saloon", -3627, 1775, 6),
        ("vehicles/wagon", -3616, 1766, 96),
        ("vehicles/compact", -3660, 1786, 35),
    ]:
        if _free(x, y, .5): out.append((name, x, y, ground(x, y) + .02, rot, 1.0))
    return out