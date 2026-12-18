"""Cell c-11_12 (Горна баня / източната страна на бл.15-20): the courts between the
Бс-69 panel rows and the two towers.  Worn paved ribbons from each entrance to the
parking and the service road, concrete aprons along the street faces, clothes lines
strung in the inner courts, benches and bins under the court trees.  Nothing stands
in a traffic lane or inside a footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.15        # worn ribbon 2 cm above the ground paths (0.13) so nothing flickers

# worn paths through the courts: polyline, width, tint
PATHS = [
    # court between the two panel rows, south to north
    ([(-3880, 826), (-3870, 836), (-3856, 858), (-3844, 876)], 1.8, "#c6c2b8"),
    # court west of the boulevard, past the towers
    ([(-3920, 860), (-3906, 884), (-3896, 906), (-3890, 926)], 2.0, "#c9c5bb"),
    # north court at the head of the panel row
    ([(-3934, 918), (-3922, 934), (-3912, 948)], 1.8, "#c8c4ba"),
    # north court between the two short blocks
    ([(-3900, 944), (-3888, 950), (-3876, 954)], 1.6, "#c6c2b8"),
]

CLOTHESLINES = [
    ((-3862, 842), (-3857, 846)),   # court between the panel rows
    ((-3910, 900), (-3906, 904)),   # court west of the boulevard
    ((-3920, 930), (-3916, 934)),   # north court
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, tint, dz, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("paving_slab", g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("paving_slab", poly, dz + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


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
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    for pts, w, tint in PATHS:
        _ribbon(m, pts, w, tint, PAVE_Z, step, r, lod == 0)
    if lod == 0:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    # benches in the courts, a few metres from the mapped court trees
    for x, y, rot in ((-3856, 858, 130), (-3844, 876, 150), (-3896, 906, 40), (-3916, 928, 60), (-3876, 954, 100)):
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y in ((-3910, 881), (-3942, 848), (-3876, 954)):      # bins at the court ends
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0