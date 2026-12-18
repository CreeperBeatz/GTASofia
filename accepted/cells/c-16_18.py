"""c-16_18 - Suhodol village centre: footpaths worn into the commons, benches under the
trees, clothes lines in the gardens, tables and a few parked cars by the shops.
Sizes in metres; every height comes from ground(x, y)."""
import math
import shapely
from ks import ground, rng

# ---- worn paths across the commons (the meadow): centre lines, width, material, tint
PATHS = [
    ([(-4984, 2068), (-4976, 2080), (-4962, 2090), (-4946, 2096), (-4928, 2100),
      (-4910, 2103), (-4894, 2106), (-4884, 2108)], 1.4, "gravel", "#b8ac92"),
    ([(-4962, 2090), (-4956, 2104), (-4949, 2118), (-4943, 2132), (-4940, 2142)], 1.1, "gravel", "#c2bba8"),
    ([(-4894, 2106), (-4884, 2108)], 1.1, "gravel", "#b8ac92"),
    ([(-4940, 2142), (-4930, 2146), (-4918, 2148)], 0.9, "gravel", "#c2bba8"),
]
PATH_DZ = 0.09            # 3 cm above the grass drape: worn earth, no flicker


def _worn(pts, r, amp=.5):
    """Jitter the centre line so the track wanders like a real footpath, not a ruler line."""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        j = r.uniform(-amp, amp)
        out.append((mx - dy / L * j, my + dx / L * j))
        out.append(b)
    return out

# ---- clothes lines in the gardens: (x0, x1, y); poles + wire + two cloths
CLOTHES = [(-4977, -4970, 2008), (-4955, -4948, 2152)]
CLOTH_H = 2.15

GRASS_DZ = 0.06           # grass / yard drape height


def build(cell, m, lod):
    if lod >= 1:
        return                                   # far away the paths are a tint, not geometry
    r = rng(cell, "worn")
    for pts, wd, mat, col in PATHS:
        g = shapely.LineString(_worn(pts, r)).buffer(wd / 2, cap_style=1, join_style=1)
        m.drape(mat, g, PATH_DZ, 2.0, color=col)
    for x0, x1, y in CLOTHES:
        for x in (x0, x1):
            zg = ground(x, y)
            m.tube("metal_dark", [(x, y, zg - .05), (x, y, zg + CLOTH_H)], .04, 6)
        z = ground(x0, y)
        m.tube("metal_dark", [(x0, y, z + CLOTH_H), (x1, y, z + CLOTH_H)], .012, 4)
        r = rng(x0, y, "cloth")
        for i in range(2):                       # a faded sheet or two on the line
            u = x0 + (x1 - x0) * (.25 + .5 * i)
            w = .8 + .3 * r.random()
            col = r.choice(["#e8e6df", "#b9c4c9", "#d9c9a8"])
            m.quad("fabric", (u - w / 2, y, z + CLOTH_H - .05), (u + w / 2, y, z + CLOTH_H - .05),
                   (u + w / 2, y, z + CLOTH_H - .85), (u - w / 2, y, z + CLOTH_H - .85), color=col)


def place(cell):
    g = ground
    # benches under the big trees beside the paths
    yield "furniture/bench", -4961, 2093, g(-4961, 2093) + GRASS_DZ, -95, 1.0
    yield "furniture/bench", -4941, 2143, g(-4941, 2143) + GRASS_DZ, 175, 1.0
    # by the shops: a bin and two tables on the yard
    yield "furniture/bin_steel", -4824, 2064, g(-4824, 2064) + GRASS_DZ, 20, 1.0
    yield "furniture/picnic_table", -4826.5, 2066, g(-4826.5, 2066) + GRASS_DZ, 15, 1.0
    yield "furniture/picnic_table", -4831, 2066.5, g(-4831, 2066.5) + GRASS_DZ, -20, 1.0
    # two cars left in the yard between the sheds
    yield "vehicles/hatch", -4846, 2096, g(-4846, 2096), 5, 1.0
    yield "vehicles/compact", -4852, 2102, g(-4852, 2102), 95, 1.0
    # a small car park: two on the grass by Diavolo, two in the fast-food yard
    yield "vehicles/logan", -4818.0, 2136.5, g(-4818.0, 2136.5) + GRASS_DZ, 90, 1.0
    yield "vehicles/wagon", -4817.4, 2141.4, g(-4817.4, 2141.4) + GRASS_DZ, 87, 1.0
    yield "vehicles/vaz", -4808.0, 2064.0, g(-4808.0, 2064.0) + GRASS_DZ, 178, 1.0
    yield "vehicles/ducato", -4803.0, 2064.5, g(-4803.0, 2064.5) + GRASS_DZ, 182, 1.0
    # shrubs softening the path ends
    yield "trees/shrub", -4970, 2082, g(-4970, 2082) + GRASS_DZ, 0, 1.1
    yield "trees/shrub", -4935, 2097, g(-4935, 2097) + GRASS_DZ, 40, 0.9