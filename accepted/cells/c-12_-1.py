"""Cell c-12_-1 (Knyazhevo NE / Княжево-североизток): the village half of the
neighbourhood.  A worn gravel lane runs between the two garage blocks on
Доброволец / Поточе, gravel aprons in front of the garage doors that face
open ground, two clothes lines in the garden gaps, and a bench + bin under
the street trees by the pavement.  Nothing tall near a carriageway, nothing
inside a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

UNPAVE_Z = 0.10      # dirt / gravel: above the 0.06 grass, below the 0.13 pavement
PAV_ON = 0.15        # gravel laid on top of an existing pavement (2 cm clear)

# worn gravel lane between the garages on Доброволец (w442498324) and Поточе (w442498290)
VILLAGE = [(-4055.0, -1662.0), (-4051.5, -1650.0), (-4049.0, -1640.0), (-4048.8, -1633.0)]

# gravel aprons in front of the garage doors (polygon, dz over ground)
APRONS = [
    ([(-4119.8, -1743.6), (-4121.8, -1741.7), (-4127.4, -1747.6), (-4125.4, -1749.5)], UNPAVE_Z),  # w442498473, door to Поточе
    ([(-4050.8, -1623.3), (-4053.1, -1621.8), (-4056.0, -1626.6), (-4053.7, -1628.0)], PAV_ON),   # w442498290, on the pavement
    ([(-4018.1, -1773.9), (-4019.5, -1771.5), (-4007.3, -1764.3), (-4005.9, -1766.6)], UNPAVE_Z),  # w442498279, doors on the Сърнела side
]

CLOTHESLINES = [
    ((-4069.0, -1771.5), (-4065.8, -1769.2)),   # gap between w442498354 and w442498433
    ((-4128.0, -1705.0), (-4124.5, -1702.5)),   # gap between w442491628 and w442491657
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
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
    r = rng(cell, "village")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _ribbon(m, VILLAGE, 2.5, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for poly, dz in APRONS:
            g = shapely.Polygon(poly)
            m.drape("gravel", g, dz, 8, "#b5ab97")
            for _ in range(2):                        # oil stains and loose gravel
                cx = r.uniform(min(p[0] for p in poly) + 0.4, max(p[0] for p in poly) - 0.4)
                cy = r.uniform(min(p[1] for p in poly) + 0.4, max(p[1] for p in poly) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("gravel", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        dz + 0.02, 2, r.choice(("#94897a", "#c6bcaa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -4128.9, -1751.0, 163),  # by tree (-4129.8,-1750.0), faces Поточе
        ("furniture/bench_iron", -4119.0, -1732.0, 180),  # by tree (-4117.3,-1731.0), on the pavement
        ("furniture/bench", -4163.5, -1711.5, 0),         # yard tree (-4163.0,-1711.0)
        ("furniture/bin_steel", -4127.5, -1752.5, 0),     # next to the first bench
        ("furniture/bin_steel", -4117.8, -1730.8, 0),     # next to the second bench
        ("furniture/bin_steel", -4162.0, -1710.5, 0),     # next to the third bench
        ("furniture/container", -4126.2, -1744.6, 56),    # grey 1.1 m3 pair by the garage w442498473
        ("furniture/container", -4125.3, -1743.3, 56),    # aligned with Поточе
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()