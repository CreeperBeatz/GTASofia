"""Cell c11_34 (Nadehda 1 mahana, west): worn paved ribbons through the courts of
бл.112 / бл.114 / бл.115 / бл.120, a dirt track across the fenced yard of ДГ №172
„София", and two clothes lines strung in the courts.  Nothing tall goes near a
carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # dirt: above the 0.06 grass, below the pavement

# worn paved ribbons: polyline, width, material, base tint
PATHS = [
    # blk.115 service side, across the court between blk.115 and blk.120, to the blk.120 back
    ([(530.5, 5331.0), (536.0, 5327.5), (542.0, 5325.0), (549.0, 5323.0), (556.0, 5324.5), (562.0, 5327.0)], 2.0, "paving_slab", "#c6c2b8"),
    # blk.114 facade towards the Сава Филаретov side
    ([(474.5, 5364.5), (479.5, 5361.0), (484.5, 5358.5)], 2.0, "paving_slab", "#c9c5bb"),
]

# dirt tracks (gravel): kindergarten yard from the building towards the Кирил Дрангов footway
DIRT = [
    ([(534.5, 5238.0), (532.5, 5240.5), (530.5, 5242.5)], 1.8, "gravel", "#c3b9a3"),
]

CLOTHESLINES = [
    ((477.5, 5362.0), (482.0, 5359.5)),   # blk.114 facade, in the grass strip
]

FABRIC = ("#8d99a6", "#a6766b", "#7d8a7c", "#b08a5e", "#6f7d8a", "#9a6a6a")   # dusty towels and shirts, nothing pale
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
    ts = sorted(r.uniform(0.24, 0.76) for _ in range(3))
    ts = [ts[0], max(ts[1], ts[0] + 0.15), max(ts[2], ts[1] + 0.15)]   # no two shirts on the same pole spot
    for t in ts:
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * r.uniform(0.3, 0.55) for k in range(3))
        drop = r.uniform(0.65, 1.0)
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
    for pts, w, mat, tint in DIRT:
        _ribbon(m, pts, w, mat, tint, UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 554.0, 5327.5, 205),   # blk.115/120 court, under the tree (551,5326)
        ("furniture/bench", 480.5, 5358.5, 135),        # blk.114 facade, by the tree (477,5360)
        ("furniture/bin_steel", 530.0, 5331.5, 20),     # blk.115 path head
        ("furniture/bin_steel", 561.0, 5328.5, 110),    # blk.120 path foot
        ("furniture/block", 552.0, 5320.8, 30),         # court, beside the path
        ("furniture/trashbag", 553.1, 5320.4, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()