"""Cell c36_04 (Iztok out, east end): the worn walk through the strip of park
between the embassy walls and Obretinov street (it crosses two mapped paths, so
the ribbon rides 2 cm above them), the little court path among the houses with
two clothes lines strung between poles, and the playground at its mapped point."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
OVER_Z = 0.15        # where a mapped path_paved already lies: 2 cm above it, no flicker

# ribbons: polyline, width, material, base tint, dz
PATHS = [
    # park walk, south entrance -> north, between the buildings and the street trees
    ([(5545, -694), (5546, -685), (5546, -670), (5545, -655), (5544, -640), (5543, -625)],
     1.8, "paving_slab", "#c6c2b8", OVER_Z),
    # house court path near (5410,-690)
    ([(5404, -692), (5410, -688), (5418, -686)], 1.4, "paving_slab", "#c9c5bb", PAVE_Z),
]

CLOTHESLINES = [
    ((5406.0, -690.5), (5411.5, -688.0)),   # house court, west half
    ((5412.5, -687.5), (5416.5, -686.5)),   # house court, east half
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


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
    r = rng(cell, "park")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint, dz in PATHS:
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    PLAY = ("furniture/swing", "furniture/slide", "furniture/spring_rider", "furniture/seesaw")
    for n, x, y, rot, k in (
        # playground at the mapped point (5544,-690), next to the mapped bench
        ("furniture/swing", 5543.2, -691.0, 0, 1.0),
        ("furniture/slide", 5545.8, -689.0, -147, 1.0),     # chute lands inside the set
        ("furniture/spring_rider", 5544.0, -687.2, 90, 0.9),
        # park benches along the walk (the two mapped ones are placed by furniture)
        ("furniture/bench_iron", 5547.5, -678.0, 180, 1.0),
        ("furniture/bench", 5546.5, -652.0, 195, 1.0),
        ("furniture/bench_iron", 5542.3, -676.0, 0, 1.0),
        ("furniture/bin_steel", 5546.2, -668.0, 0, 1.0),
        ("furniture/bin_steel", 5547.0, -692.5, 30, 1.0),   # park south entrance
    ):
        z = ground(x, y) + (0.06 if n in PLAY else 0.0)
        yield n, x, y, z, rot + r.uniform(-6, 6), k * (0.95 + 0.1 * r.random())