"""c21_27: the railway station side, the park with its paved paths and the
small shops row. The park paths already exist in the data; this adds the
three flagpoles by the station and a few benches and bins along the paths.
"""
import math

from shapely.geometry import Point

from ks import ground, rng, surfaces

# ---------------------------------------------------------------- constants
# flagpoles: x, y, height, direction the flag flies (deg)
FLAGPOLES = [((2558.3, 3872.8), 7.0, 120.0), ((2560.3, 3871.8), 7.0, 132.0), ((2562.2, 3870.9), 7.0, 144.0)]
FLAG_L, FLAG_BAND = 2.4, 0.5
BULGARIAN = (("#e8e6e1", 0.0), ("#2f7d51", 1.0), ("#b23a30", 2.0))
# benches: position, facing direction (deg); bins: next to a bench
BENCHES = [((2505.0, 3895.0), 200.0), ((2420.0, 3895.0), 90.0), ((2541.0, 3990.0), 180.0)]
BINS = [((2506.7, 3896.6), "bin_steel"), ((2421.7, 3896.6), "bin_stone")]

_DZ = dict((("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
            ("path_unpaved", .02), ("grass", .06), ("wood", .06), ("playground", .06),
            ("pitch", .06), ("flowerbed", .06), ("yard", .06)))


def _cls(S, x, y):
    for k in ("building", "carriageway", "tram_bed", "water", "parking", "industrial") + tuple(_DZ):
        g = S.get(k)
        if g and g.contains(Point(x, y)):
            return k
    return "grass"


def _flagpole(m, x, y, h, rot, r):
    """Silver pole on a concrete base, Bulgarian tricolour hanging from the top."""
    z = float(ground(x, y))
    m.tube("concrete", [(x, y, z - .02), (x, y, z + .3)], .13, sides=10, color="#b9b6ae")
    m.tube("metal", [(x, y, z - .05), (x, y, z + h)], .045, sides=8, color="#d9d9d6")
    m.tube("metal", [(x, y, z + h), (x, y, z + h + .14)], .055, sides=8, color="#c9c9c6")
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)                 # flight direction
    sag = r.uniform(.12, .25)
    for color, i in BULGARIAN:
        zt = z + h - .2 - i * FLAG_BAND               # top edge of this band
        zb = zt - FLAG_BAND
        for t0, t1, d0, d1 in ((0.0, .55, 0.0, .3), (.55, 1.0, .3, 1.0)):
            p = lambda t, zz: (x + ux * FLAG_L * t + .05, y + uy * FLAG_L * t + .05, zz)
            m.quad("fabric", p(t0, zt - d0 * sag), p(t0, zb - d0 * sag),
                   p(t1, zb - d1 * sag), p(t1, zt - d1 * sag), color=color)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "detail")
    for (x, y), h, rot in FLAGPOLES:
        _flagpole(m, x, y, h, rot + r.uniform(-6, 6), r)


# ---------------------------------------------------------------- place
def place(cell):
    from ks import roads as RO
    S = surfaces(cell)
    for (x, y), rot in BENCHES:
        if RO.in_lane(x, y, .25):
            continue
        yield "furniture/bench", x, y, float(ground(x, y)) + _DZ.get(_cls(S, x, y), .06), rot, .92 + .16 * rng(x, y, "b").random()
    for (x, y), name in BINS:
        if RO.in_lane(x, y, .25):
            continue
        yield "furniture/" + name, x, y, float(ground(x, y)) + _DZ.get(_cls(S, x, y), .06), rng(x, y, "bin").uniform(0, 360), 1.0