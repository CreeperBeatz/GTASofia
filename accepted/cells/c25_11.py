"""Cell c25_11 (Lozenets North / Лозенец-север): worn paving slabs through the
tight courts between the 1930s-1960s blocks along Крум Попов, Университетска,
Синчец and Кокиче, a gravel yard by the Университетска 17 garages and by the
Неразделни service lane, clothes lines and tyre flowerbeds in the courts.
Every patch is clipped against the building footprints and the traffic lanes,
so nothing stands in a roadway or inside a house."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng
from ks import roads as R
from ks.data import D

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
GRAVE_Z = 0.05       # gravel yard

# everything my geometry must not touch: building footprints +0.4 m, lanes +0.15 m
_near = shapely.box(3190, 590, 3410, 810)
_BLOCK = shapely.union_all(
    [b.poly().buffer(0.4) for b in D.buildings if b.poly().intersects(_near)] +
    [R.line(r).buffer(r["width"] / 2 + 0.15, cap_style=2) for r in R.drivable()
     if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(_near)])


def _clip(g):
    """Removes buildings and roadways from an area; keeps the rest."""
    q = shapely.make_valid(g).difference(_BLOCK)
    return q if (q is not None and not q.is_empty) else None


def _free(x, y):
    return not _BLOCK.contains(shapely.Point(x, y))


# courtyard ribbons: polyline, width, material, tint
PATHS = [
    # court A: wedge between Орфей 1 / Орфей 1 (6-storey) and Крум Попов 22
    ([(3244.0, 652.0), (3250.0, 651.0), (3256.0, 652.0)], 1.6, "paving_slab", "#c7c3b9"),
    # court A -> south between Орфей 4 and the Кр. Попов 18 block, to the trees
    ([(3243.0, 676.0), (3241.0, 686.0), (3242.0, 696.0)], 1.6, "paving_slab", "#c4c0b6"),
    # court B: the tree alley between Кр. Попов 16 / Кр. Попов 11 and Кр. Попов 14
    ([(3286.0, 735.0), (3294.0, 734.0), (3302.0, 734.5), (3310.0, 735.0)], 1.8, "paving_slab", "#c8c4ba"),
    # court B west arm towards Синчец 2 and office Кокиче 3
    ([(3286.0, 735.0), (3278.0, 741.0), (3270.0, 748.0)], 1.6, "paving_slab", "#c5c1b7"),
    # court C: between Синчец 4 / Синчец 2 and the Кокиче houses
    ([(3250.0, 754.0), (3258.0, 755.0), (3266.0, 755.5), (3274.0, 755.0)], 1.8, "paving_slab", "#c6c2b8"),
    # Кокиче west: north of Кокиче 12 / 14 towards Кокиче 10
    ([(3216.0, 795.0), (3222.0, 796.0), (3228.0, 796.0)], 1.6, "paving_slab", "#c4c0b6"),
]

# concrete / gravel yards: box + tint (clipped like everything else)
APRONS = [
    ((3307.0, 613.0), (3319.0, 621.0), "#a9a59d"),   # Universalist 17 garages, front yard
    ((3368.0, 771.0), (3375.0, 780.0), "#a5a199"),   # gravel by the Неразделни service lane
]

# clothes lines: (p0, p1) in the courts
LINES = [
    ((3289.0, 737.0), (3295.0, 736.5)),   # court B, north of the tree alley
    ((3258.0, 757.5), (3264.0, 758.0)),   # court C, south of the path
    ((3224.5, 789.0), (3229.0, 788.5)),   # Кокиче west, between Кокиче 12 and 10
]

# tyre flowerbeds: centre, radius
BEDS = [
    ((3292.0, 736.5), 0.9),
    ((3265.0, 752.0), 1.0),
    ((3238.0, 694.0), 1.0),
    ((3227.0, 787.0), 0.9),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
BED_PLANTS = ("#7a8a5a", "#8a9468", "#6e7e52")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the clipped ribbon, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = _clip(line.buffer(w / 2, cap_style=1, join_style=1))
    if g is None:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 10))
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
    if not (_free(x0, y0) and _free(x1, y1)):
        return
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


def _bed(m, c, rad, r):
    """A flat ring of old tyres with plants inside."""
    cx, cy = c
    n = 10
    g = ground(cx, cy)
    ring_o, ring_i = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        ring_o.append((cx + (rad + 0.28) * math.cos(a), cy + (rad + 0.28) * math.sin(a)))
        ring_i.append((cx + (rad - 0.05) * math.cos(a), cy + (rad - 0.05) * math.sin(a)))
    soil = _clip(shapely.Polygon(ring_i))
    if soil is not None:
        m.drape("soil", soil, 0.10, 2, "#6e5f4c")
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = cx + rad * math.cos(a), cy + rad * math.sin(a)
        if not _free(x, y):
            continue
        m.tube("rubber", [(x, y, g + 0.06), (x, y, g + 0.32)], 0.26, 8,
               r.choice(("#3a3a38", "#4a4440", "#54483e")))
    for _ in range(5):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(0, rad - 0.35)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        if not _free(x, y):
            continue
        m.tube("leaf", [(x, y, g + 0.10), (x, y, g + r.uniform(0.45, 0.7))],
               r.uniform(0.16, 0.26), 5, r.choice(BED_PLANTS))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if not fine:
        return
    for (x0, y0), (x1, y1), tint in APRONS:
        g = _clip(shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        if g is None:
            continue
        m.drape("gravel", g, GRAVE_Z, 8, tint)
        for _ in range(3):
            cx = r.uniform(min(x0, x1) + 0.5, max(x0, x1) - 0.5)
            cy = r.uniform(min(y0, y1) + 0.5, max(y0, y1) - 0.5)
            s = r.uniform(0.4, 1.0)
            p = _clip(shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7))
            if p is None or p.area < 0.3:
                continue
            m.drape("soil", p, GRAVE_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa", "#7d7a72")))
    for p0, p1 in LINES:
        _clothesline(m, p0, p1, r)
    for c, rad in BEDS:
        _bed(m, c, rad, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", 3234.0, 704.0, 95),         # under the tree (3233,705)
        ("furniture/bench_iron", 3298.0, 736.8, 25),    # court B, by the tree alley
        ("furniture/bin_steel", 3305.5, 736.0, 60),     # court B entrance
        ("furniture/bench", 3262.0, 757.5, 190),        # court C, by tree (3259,754)/(3268,759)
        ("furniture/bin_steel", 3272.0, 752.5, 210),    # court C
        ("furniture/bench_flat", 3265.5, 758.0, 100),   # court C south side
        ("furniture/bike_rack", 3272.0, 758.0, 90),     # office Кокиче 3 entrance
        ("furniture/bin_stone", 3226.0, 790.0, 30),     # Кокиче west court
        ("furniture/info_board", 3257.0, 615.0, 180),   # by the читалище
    ):
        x, y = R.push_out(x, y, 0.6) or (x, y)
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()