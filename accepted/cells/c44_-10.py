"""Cell c44_-10 (Младост 2 / 3 north: the 146 m blk.223 slab, blk.230, the Т-Маркет on
Проф. д-р Васил Златарски, the two shop-banks on the boulevard, and the Александър Малинов
metro square cut by the two boulevards): worn paving across the courts and the park, paving
stubs at the metro entrances, benches and bins on the square, clothes lines in the courts,
transformer huts, aprons at the supermarket."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13
APRON_Z = 0.11
UNPAVE_Z = 0.08

# worn paved ribbons: polyline, width, material, base tint
PATHS = [
    # metro square: the paving at entrance 5 (7160.9,-3426.6); the boulevards cut the square in two
    ([(7154, -3428), (7160, -3430), (7163, -3429)], 2.4, "paving_slab", "#c6c2b8"),
    # metro square: the paving at entrance 6 (7189.5,-3437.7)
    ([(7189, -3441), (7194, -3437), (7198, -3434)], 1.8, "paving_slab", "#c5c1b7"),
    # park / playground: the walk between the benches and the play equipment
    ([(7100, -3462), (7112, -3470), (7126, -3466)], 2.0, "paving_slab", "#c8c4ba"),
    ([(7112, -3470), (7114, -3482)], 1.6, "paving_slab", "#c5c1b7"),
    # blk.223 south court, along the stairwell face, west and east of the tongue of w166111192
    ([(7050, -3488), (7064, -3486.5), (7077, -3486)], 2.0, "paving_slab", "#c6c2b8"),
    ([(7096, -3486), (7104, -3487), (7112, -3488)], 1.8, "paving_slab", "#c6c2b8"),
    # blk.230 court, between the slab and Златарски
    ([(7008, -3515), (7016, -3517), (7021, -3519)], 1.8, "paving_slab", "#c7c3b9"),
]
# dirt links through the grass where no paving is mapped
DIRT = [
    ([(7126, -3466), (7134, -3462), (7141, -3462)], 2.0, "gravel", "#c3b9a3"),
    ([(7026, -3535), (7030, -3533), (7034, -3536)], 1.6, "gravel", "#c3b9a3"),
]

# concrete aprons: Т-Маркет (w437072000) front and the service building (w437071997)
APRONS = [
    ((7028.0, -3436.0), (7044.0, -3432.0)),
    ((7003.5, -3451.5), (7010.0, -3447.5)),
]

CLOTHESLINES = [
    ((7070.0, -3452.0), (7076.0, -3454.0)),   # blk.223 court
    ((7014.0, -3526.0), (7020.0, -3528.0)),   # blk.230 court
]

HUTS = [
    (7057.0, -3443.0, 10),    # blk.223 court, west
    (7011.0, -3514.0, -20),   # blk.230 court
]

FABRIC = ("#8a8172", "#767e86", "#84786c", "#68746c", "#7c6f67", "#948e80")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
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
    for t in sorted((r.uniform(0.22, 0.40), r.uniform(0.55, 0.75))):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        wf = r.uniform(0.45, 0.72)
        top1 = tuple(top0[k] + (b[k] - a[k]) * wf for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        mid0 = tuple(top0[k] + (bot0[k] - top0[k]) * 0.55 for k in range(3))
        mid1 = tuple(top1[k] + (bot1[k] - top1[k]) * 0.55 for k in range(3))
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (mid1[0] + ox, mid1[1] + oy, mid1[2]),
                   (mid0[0] + ox, mid0[1] + oy, mid0[2]), col)
            m.quad("fabric",
                   (mid0[0] + ox, mid0[1] + oy, mid0[2]),
                   (mid1[0] + ox, mid1[1] + oy, mid1[2]),
                   (bot1[0] + ox + nx * 0.06, bot1[1] + oy + ny * 0.06, bot1[2]),
                   (bot0[0] + ox + nx * 0.06, bot0[1] + oy + ny * 0.06, bot0[2]), col)


def _hut(m, x, y, rot, r):
    gz = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    m.box("concrete", (*P(0, 0), gz + 0.12), (2.6, 1.6, 0.24), rot)
    m.box("metal", (*P(0, 0), gz + 1.15), (2.4, 1.4, 1.9), rot, color="#8d9194")
    for u in (-0.7, 0.7):
        a, b = P(u - 0.35, 0.71), P(u + 0.35, 0.71)
        m.quad("metal_dark", (*a, gz + 1.5), (*b, gz + 1.5), (*b, gz + 1.75), (*a, gz + 1.75))
    m.box("metal_dark", (*P(0.15, -0.71), gz + 0.95), (0.85, 0.05, 1.45), rot)
    for u in (-0.7, 0.7):
        m.box("metal_dark", (*P(u, -0.71), gz + 1.62), (0.7, 0.05, 0.25), rot)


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
    if not fine:
        return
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
    for x, y, rot in HUTS:
        _hut(m, x, y, rot, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        # metro square
        ("furniture/bench_iron", 7157.0, -3431.0, 90),
        ("furniture/bench_iron", 7186.0, -3435.0, 270),
        ("furniture/bin_steel", 7155.0, -3429.0, 0),
        ("furniture/bin_steel", 7188.0, -3430.0, 0),
        ("furniture/bike_rack", 7162.0, -3425.0, 90),
        ("furniture/bike_rack", 7192.0, -3437.0, 90),
        ("furniture/bollard", 7163.0, -3429.0, 0),
        ("furniture/bollard", 7185.0, -3436.0, 0),
        # park / playground
        ("furniture/bench", 7117.0, -3478.0, 0),
        ("furniture/bin_steel", 7110.0, -3472.0, 0),
        # blk.223 court
        ("furniture/bench_iron", 7078.5, -3462.4, 180),   # under tree (7077.9,-3463.6)
        ("furniture/bin_steel", 7080.0, -3485.0, 0),
        # blk.230 court
        ("furniture/bench_iron", 7012.5, -3538.0, 0),     # under tree (7011.9,-3539.1)
        ("furniture/bin_steel", 7019.0, -3527.0, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()