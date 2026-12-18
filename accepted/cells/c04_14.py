"""c04_14: the shop row along bul. Никола Мушанов, the paving-stones forecourt, houses and sheds.

Details the generic modules leave empty: bins and benches at the crossings where shoppers
stand, a bike rack by the tram crossing, small yard touches for the two houses.
"""
import math
from shapely.geometry import Point, box
from ks import D, ground, rng, surfaces
from ks import roads as R

B = box(-1000, 1200, -800, 1400)


def _ctx(cell):
    S = surfaces(cell)
    bs = [b for b in D.in_cell("buildings", cell)]
    return S, bs


def _ok(x, y, S, bs, lane=.35):
    p = Point(x, y)
    if not B.contains(p): return False
    if R.in_lane(x, y, lane): return False
    for b in bs:
        if b.poly().buffer(-.25).contains(p): return False
    return True


def _z(x, y, S):
    p = Point(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("yard", .06), ("grass", .06), ("parking", 0.0)):
        g = S.get(k)
        if g is not None and g.covers(p): return ground(x, y) + dz
    return ground(x, y)


def build(cell, m, lod):
    return                                   # the ground and props already say it; nothing floating here


def place(cell):
    S, bs = _ctx(cell)
    r = rng(cell, "c04_14")
    # ---- the forecourt: bins where people cross to the shops, benches under the plane trees
    for x, y in ((-963.2, 1291.5), (-955.4, 1288.0), (-970.5, 1281.0), (-948.6, 1296.5)):
        if _ok(x, y, S, bs): yield "furniture/bin_steel", x, y, _z(x, y, S), r.uniform(0, 360), 1.0
    # benches on the pavement edge, facing the row of shops
    for x, y, rot in ((-966.9, 1285.9, 55), (-958.0, 1293.5, 55), (-974.4, 1276.0, 55)):
        if _ok(x, y, S, bs): yield "furniture/bench", x, y, _z(x, y, S), rot, 1.0
    # bike rack near the tram-level crossing footway
    x, y = -977.5, 1210.5
    if _ok(x, y, S, bs): yield "furniture/bike_rack", x, y, _z(x, y, S), -28, 1.0
    # ---- the two houses: a bench and a bin each, out of the service lane
    for b in bs:
        if b.id in ("m45", "m183"):
            cx, cy = b.centre
            for dx, dy in ((3.5, 2.5), (-3.0, -2.5)):
                x, y = cx + dx, cy + dy
                if _ok(x, y, S, bs, .3):
                    yield "furniture/" + ("bin_steel" if dx > 0 else "bench"), x, y, _z(x, y, S), r.uniform(0, 360), 1.0