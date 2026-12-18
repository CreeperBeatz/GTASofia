"""Cell c32_18 (Centre / Oborishte, бул. Янко Сакъзов + бл. Върбица): the back
courtyard between the two 1950s rows gets worn dirt desire lines along the
building backs, two clothes lines, and a couple of bins; the park and the tram
platforms are handled by the shared modules and mapped points."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

YARD_Z = 0.09        # dirt desire line: above the 0.06 yard, below the 0.13 pavement

# worn dirt ribbons in the courtyard (polyline, width): west court and middle court
PATHS = [
    ([(4620, 2051), (4634, 2049), (4646, 2047)], 1.6),          # Върбица 3-5 backs
    ([(4666, 2046), (4682, 2048), (4700, 2047), (4718, 2050), (4730, 2051)], 1.6),
    ([(4700, 2047), (4698, 2052)], 1.2),                        # short spur south
]

CLOTHESLINES = [
    ((4624, 2048), (4630.5, 2048.7)),      # west court, between the backs
    ((4706, 2050.5), (4712.5, 2049.8)),    # middle court
]

FABRIC = ("#a89f90", "#8e969d", "#9b9184", "#7f8a83", "#93857d", "#aca79b")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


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
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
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
    for pts, w in PATHS:
        _ribbon(m, pts, w, "gravel", "#b1a68e", YARD_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, dz, rot in (
        ("furniture/bin_steel", 4636.0, 2052.5, 0.06, 0),      # west court, by the backs
        ("furniture/bin_steel", 4712.0, 2051.5, 0.06, 90),     # middle court
        ("furniture/bench_iron", 4716.5, 2152.0, 0.13, 200),   # park path, facing the "Арка"
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()