"""Cell c25_-5 (Vitosha North / Витоша-север, Марин Тодоров): worn paved paths
through the court between the two 6-floor brick blocks and on to the small
houses, concrete aprons at the garage row and the industry sheds, clothes
lines strung between poles in the courts.  Nothing tall near a carriageway or
inside a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface, same as ground/paths
APRON_Z = 0.13

# courtyard paths: polyline, width, material, tint
PATHS = [
    # court between w226723509 (3291..3343, -2579..-2537) and the new blocks
    ([(3346, -2548), (3352, -2534), (3358, -2522), (3364, -2512)], 1.6, "paving_slab", "#c6c2b8"),
    # spur west to the w231913600 side
    ([(3352, -2534), (3340, -2530), (3328, -2526)], 1.4, "paving_slab", "#c9c5bb"),
    # court east, past the small houses w406674037 / w406674029
    ([(3355, -2508), (3366, -2502), (3376, -2497)], 1.6, "paving_slab", "#c4c0b6"),
]

# concrete aprons (on the open sides of the garages / sheds)
APRONS = [
    ((3210.5, -2595.0), (3216.0, -2586.0)),   # w406674039 garage row, east side
    ((3300.0, -2464.0), (3305.0, -2454.0)),   # w406674022 garage row, west side
    ((3325.0, -2477.5), (3338.0, -2474.0)),   # w406674018 industrial shed, south side
]

CLOTHESLINES = [
    ((3348.0, -2544.0), (3353.0, -2540.0)),   # main court
    ((3356.0, -2520.0), (3361.0, -2516.0)),   # court north end
    ((3366.0, -2500.0), (3371.0, -2496.5)),   # east court, by the houses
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
        ("furniture/bench_iron", 3349.0, -2543.0, 110),    # main court
        ("furniture/bench", 3352.0, -2547.0, 250),          # court south end
        ("furniture/bench_iron", 3362.0, -2519.0, 70),      # court north end
        ("furniture/bench", 3368.0, -2494.0, 200),          # east court, by the houses
        ("furniture/bin_steel", 3336.0, -2555.0, 20),       # w226723509 entrance side
        ("furniture/bin_steel", 3326.0, -2524.0, 60),       # spur end by w231913600
        ("furniture/bin_steel", 3344.0, -2510.0, 130),      # court path corner
        ("furniture/container", 3316.0, -2472.0, 15),       # garage cleaning point
        ("furniture/container_green", 3220.0, -2584.0, 80), # garage row w406674039
        ("furniture/bollard", 3346.5, -2549.0, 0),          # court path head
        ("furniture/postbox", 3345.0, -2551.0, 200),        # by the block corner
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()