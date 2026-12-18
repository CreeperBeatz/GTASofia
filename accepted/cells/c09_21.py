"""Cell c09_21 (ЖК Илинден / Разсадника edge): the paved entrance walk along the
north face of blk.54 (the 1969 block with the Пчела bakery), the dirt village lane
between the old houses, a narrow alley north of blk.54, and clothes lines in the
village gaps.  The shop pavements are already mapped; nothing is paved over them."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.08      # village dirt: above the 0.06 grass, below the pavement

# paved / dirt ribbons: polyline, width, material, base tint
PATHS = [
    # blk.54 north face, the entrance walk (trimmed east of Димитър Матов)
    ([(130, 2731), (119.5, 2735.4), (100.6, 2739.3), (81.7, 2743.3), (62.9, 2747.3), (44, 2751.3), (25.2, 2755.2)],
     2.0, "paving_slab", "#c6c2b8"),
    # blk.52 / blk.46 north side
    ([(170, 2722), (185, 2722), (196, 2721)], 2.0, "paving_slab", "#c9c5bb"),
]

# the village lane between the old houses (unmapped dirt track)
VILLAGE = [(58, 2648), (66, 2642), (74, 2640), (82, 2640), (90, 2638), (98, 2636)]

# the narrow alley north of blk.54, between it and blk.45
ALLEY = [(134, 2745), (135, 2760), (136, 2775), (137, 2790)]

# entrance pad at the blk.54 east-end door (the walk stops short of the lane)
PADS = [
    (140.1, 2726.9, 1.8),
]

# clothes lines in the village gaps
CLOTHESLINES = [
    ((66, 2638.5), (72, 2638)),
    ((90, 2634), (96, 2633)),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L          # line normal, for the cloth
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    _ribbon(m, VILLAGE, 2.5, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    _ribbon(m, ALLEY, 2.0, "gravel", "#c0b6a0", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for x, y, rad in PADS:
            m.drape("concrete", Point(x, y).buffer(rad, resolution=10), PAVE_Z, 4, "#b3aea2")
            m.drape("concrete", Point(x + 0.4, y - 0.3).buffer(rad * 0.45, resolution=8),
                    PAVE_Z + 0.02, 2, "#9d998f")
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", 16.0, 2730.0, 90),       # blk.54 west end, by the door
        ("furniture/bench", 55.0, 2712.0, 0),            # blk.54 south side, by the playground
        ("furniture/bin_steel", 30.0, 2754.0, 0),        # blk.54 north walk
        ("furniture/bin_steel", 70.0, 2746.0, 0),
        ("furniture/bin_steel", 110.0, 2736.0, 0),
        ("furniture/bin_steel", 135.0, 2727.0, 0),       # blk.54 east end
        ("furniture/bench", 58.0, 2772.0, 180),          # north of blk.54, by the new house
        ("furniture/bench", 131.0, 2760.0, 90),          # alley head by blk.52
        ("furniture/bin_steel", 135.0, 2750.0, 0),
        ("furniture/bench", 138.0, 2764.0, 90),
        ("furniture/bench", 169.0, 2682.0, 0),           # by the small shop row (ПЪЗЕЛ)
        ("furniture/bin_steel", 169.0, 2684.0, 0),
        ("furniture/bin_steel", 196.0, 2609.0, 0),       # south end, by the 2000s blocks
        ("furniture/bollard", 149.0, 2661.0, 0),
        ("furniture/bollard", 154.0, 2662.0, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()