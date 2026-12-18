"""Cell c27_-5 (Vitosha North, Чавдар Мутафов / Филип Кутев): worn paved paths
through the court of the 6-floor block with the ground-floor shops, a path
through the gap between the houses north of the kindergarten, concrete aprons
at the two garage rows, clothes lines in the courts.  Nothing tall near a
carriageway or inside a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13
APRON_Z = 0.13

# courtyard paths: polyline, width, material, tint
PATHS = [
    # w231068768 (6-fl, 14 shops): path along its south face
    ([(3730, -2446), (3745, -2443), (3760, -2442), (3775, -2441)], 1.8, "paving_slab", "#c6c2b8"),
    # spur north between w166213878 and w231068768 / w166217196
    ([(3724, -2448), (3726, -2438), (3728, -2428)], 1.4, "paving_slab", "#c9c5bb"),
    # gap between the houses north of the kindergarten
    ([(3663, -2578), (3663, -2570)], 1.4, "paving_slab", "#c4c0b6"),
]

# concrete aprons (on the open sides of the garages)
APRONS = [
    ((3703.0, -2543.5), (3717.0, -2540.0)),   # w330301589 garages, north side
    ((3712.0, -2538.0), (3723.0, -2535.0)),   # w461225688 garages, south side
]

CLOTHESLINES = [
    ((3740.0, -2444.0), (3745.0, -2441.0)),   # w231068768 court
    ((3725.0, -2451.0), (3730.0, -2448.0)),   # court by the houses
]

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
        col = r.choice(("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2"))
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
        ("furniture/bench_iron", 3660.0, -2585.0, 150),    # kindergarten yard, in the shade
        ("furniture/slide", 3661.0, -2584.0, 210),          # kindergarten playground
        ("furniture/seesaw", 3665.0, -2586.0, 30),          # kindergarten playground
        ("furniture/bench", 3698.0, -2572.0, 250),          # yard path end, by the houses
        ("furniture/bin_steel", 3748.0, -2440.0, 20),       # w231068768 shop entrance
        ("furniture/bin_steel", 3726.0, -2452.0, 130),      # court by the houses
        ("furniture/bench_iron", 3750.0, -2442.0, 265),     # shop court
        ("furniture/container", 3720.0, -2538.0, 15),       # garage row cleaning point
        ("furniture/container_green", 3706.0, -2540.0, 95), # garage row w330301589
        ("furniture/trashbag", 3722.5, -2536.5, 0),         # beside the container
        ("furniture/bollard", 3700.0, -2570.0, 0),          # yard path head
        ("furniture/bollard", 3712.0, -2544.0, 0),          # garage apron corner
        ("furniture/postbox", 3742.0, -2445.0, 200),        # by the shops
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()