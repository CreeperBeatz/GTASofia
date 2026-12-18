"""Cell c04_24 (бл.81-83 towers and the 93-98 row): worn paving-slab paths in the
tower courts, a path east of бл.98, a clothes line in the court between бл.96 and
бл.98, and a concrete apron along the garage row by the power line south of
бул. Царица Йоанна. Benches and bins under the court trees. Nothing tall in a
traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
APRON_Z = 0.13       # concrete apron

# courtyard ribbons: polyline, width, material, base tint
PATHS = [
    # tower 83 court, along the service road edge
    ([(-910, 3341), (-905, 3333), (-904, 3325), (-908, 3317)], 2.0, "paving_slab", "#c6c2b8"),
    # tower 82 court, south-west corner
    ([(-878, 3305), (-872, 3298), (-866, 3292)], 1.8, "paving_slab", "#c9c5bb"),
    # tower 81 court, east side
    ([(-812, 3290), (-806, 3296), (-804, 3304)], 1.8, "paving_slab", "#c4c0b6"),
    # east of blk.98, up to its entrance
    ([(-828, 3262), (-826, 3270), (-827, 3280)], 1.6, "paving_slab", "#c6c2b8"),
]

# concrete apron on the south side of the garage row m1904523372
APRONS = [((-966.0, 3366.3), (-945.0, 3368.7))]

CLOTHESLINES = [
    ((-840.0, 3246.0), (-835.0, 3243.0)),   # open court SE of blk.96, by trees (-841,3241)/(-838,3250)
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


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
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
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
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -906.0, 3335.0, 90),     # tower 83 court, by tree (-908,3344)
        ("furniture/bin_steel", -909.0, 3329.0, 0),
        ("furniture/bench", -888.0, 3309.0, 0),           # tower 82 court, trees (-889,3315)/(-886,3305)
        ("furniture/bin_steel", -885.0, 3306.0, 40),
        ("furniture/bike_rack", -891.0, 3312.0, 90),      # tower 82 west side
        ("furniture/bench", -815.0, 3287.0, 0),           # tower 81 court, trees (-812,3282)/(-801,3286)
        ("furniture/bin_steel", -811.0, 3284.0, 0),
        ("furniture/bench", -860.0, 3258.0, 60),          # north of blk.96, tree (-857,3265)
        ("furniture/bin_steel", -857.0, 3255.0, 0),
        ("furniture/bin_steel", -970.0, 3362.0, 0),       # corner shop w1419701266, north corner
        ("furniture/bin_steel", -950.0, 3367.0, 0),       # garage row apron
        ("furniture/trashbag", -946.0, 3367.4, 0),
        ("furniture/picnic_table", -823.0, 3247.0, 20),   # south-east green, trees (-826,3244)/(-822,3260)
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()