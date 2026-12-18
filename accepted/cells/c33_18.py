"""Cell c33_18 (Oborishte Southeast): the clinic / rayon compound north of
бул. Мадрид gets a paved entry court with walkways, benches, bins and a flower
bed; the villa quarter south of the boulevard gets worn gravel paths, a paved
forecourt on Франсис де Пресансе and a clothes line in the shared garden."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # paved surface above terrain, same as ground/paths
DIRT_Z = 0.09        # gravel / dirt: above the 0.06 grass, below the pavement
SOIL_Z = 0.12

# villa-quarter worn paths (polyline, width)
PATHS = [
    ([(4932, 2051.5), (4940, 2054), (4950, 2057), (4962, 2059), (4972, 2061)], 1.4),   # shared garden E of Мърфи 22А
]

# paved forecourts / entry court (box x0,y0,x1,y1, material, dz)
PAVED = [
    ((4963.5, 2013.1, 4973.0, 2015.2), "paving_slab", PAVE_Z),   # Франсис де Пресансе 9/11, by the street
    ((4861.0, 2122.0, 4874.0, 2166.0), "paving_slab", PAVE_Z),   # entry court between the rayon, garages and the clinic
]

# compound walkways (polyline, width)
WALKS = [
    ([(4868, 2110), (4868, 2124)], 2.2),                          # service road -> entry court
    ([(4868, 2156), (4880, 2160), (4886, 2164)], 2.0),            # court -> admin / hospital side
    ([(4866, 2160), (4858, 2161.5)], 2.0),                        # court -> clinic entrance
]

# soil flower bed at the court entrance
BEDS = [((4861.5, 2119.0, 4866.5, 2120.5),)]

CLOTHESLINES = [((4957, 2055), (4963, 2055.8))]                    # shared garden west of the garage

FABRIC = ("#a89f90", "#8e969d", "#9b9184", "#7f8a83", "#93857d", "#aca79b")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
PAVE_DARK = ("#b2aea4", "#a8a49a")
PAVE_LIGHT = ("#d6d2c8", "#dedad0")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.0)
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
    r = rng(cell, "villas")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w in PATHS:
        _ribbon(m, pts, w, "gravel", "#b5aa92", DIRT_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    for (x0, y0, x1, y1), mat, dz in PAVED:
        g = shapely.box(x0, y0, x1, y1)
        m.drape(mat, g, dz, step, "#c6c2b8")
        if fine:
            for _ in range(max(2, int((x1 - x0) * (y1 - y0) / 30))):
                cx = r.uniform(x0 + 0.5, x1 - 0.5)
                cy = r.uniform(y0 + 0.5, y1 - 0.5)
                s = r.uniform(0.4, 1.1)
                m.drape(mat, shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        dz + 0.02, 2, r.choice(PAVE_DARK + PAVE_LIGHT))
    for pts, w in WALKS:
        _ribbon(m, pts, w, "paving_slab", "#c9c5bb", PAVE_Z, step, r, fine, PAVE_DARK + PAVE_LIGHT)
    if fine:
        for ((x0, y0, x1, y1),) in BEDS:
            m.drape("soil", shapely.box(x0, y0, x1, y1), SOIL_Z, 4, "#7d6647")
            for _ in range(14):                        # a few dull flower dots
                cx = r.uniform(x0 + 0.2, x1 - 0.2)
                cy = r.uniform(y0 + 0.2, y1 - 0.2)
                m.drape("flat", shapely.buffer(shapely.Point(cx, cy), r.uniform(0.06, 0.13), 4),
                        SOIL_Z + 0.02, 2, r.choice(("#8a4a3c", "#9a8a4a", "#6a5a72", "#a8a090")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, dz, rot in (
        # бул. Мадрид pavement: benches facing the boulevard, bins between them
        ("furniture/bench_iron", 4846.0, 2087.6, 0.06, 270),
        ("furniture/bench_iron", 4862.0, 2087.6, 0.06, 272),
        ("furniture/bench_iron", 4876.0, 2087.6, 0.06, 268),
        ("furniture/bin_steel", 4852.0, 2087.6, 0.06, 0),
        ("furniture/bin_steel", 4880.0, 2087.6, 0.13, 0),
        # the entry court of the rayon / clinic compound
        ("furniture/bench_iron", 4866.0, 2146.0, 0.13, 180),
        ("furniture/bin_steel", 4869.0, 2128.0, 0.13, 0),
        ("furniture/bin_steel", 4869.5, 2157.0, 0.13, 90),
        ("furniture/bike_rack", 4877.0, 2165.0, 0.13, 0),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()