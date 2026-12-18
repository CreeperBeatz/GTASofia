"""Cell c00_00 (Buxton North / Бъкстон-север): worn paved ribbons through the
courtyards of бл.108 / бл.110 and around бл.63, the dusty village lane of
Народен певец, concrete aprons in front of the four garage blocks, and a few
clothes lines strung between poles in the courts.  Nothing tall goes near a
carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # dirt lane: above the 0.06 grass, below the pavement
APRON_Z = 0.13       # concrete apron, same as a pavement

# courtyard / lane ribbons: polyline, width, material, base tint
PATHS = [
    # Ivan Susani -> blk.110 west court -> blk.108 south court
    ([(-1738, -1502), (-1736, -1512), (-1731, -1521), (-1726, -1524)], 2.0, "paving_slab", "#c6c2b8"),
    ([(-1758, -1506), (-1754, -1514), (-1748, -1522), (-1744, -1524)], 1.8, "paving_slab", "#c9c5bb"),
    # blk.110 court -> south of the block -> private parking apron
    ([(-1726, -1526), (-1729, -1538), (-1730, -1548), (-1722, -1550), (-1712, -1551), (-1702, -1550), (-1694, -1546)], 1.6, "paving_slab", "#c4c0b6"),
    # blk.63 court: from Goljam Bratan side down between the tower and the low block
    ([(-1774, -1443), (-1775, -1434), (-1775, -1426)], 2.0, "paving_slab", "#c8c4ba"),
]

# Naroden petec village lane: unmapped dirt track between the houses
VILLAGE = [(-1748, -1584), (-1738, -1582), (-1726, -1583), (-1714, -1582),
           (-1706, -1584), (-1698, -1586), (-1688, -1584), (-1676, -1583),
           (-1668, -1584), (-1658, -1582), (-1650, -1583)]

# concrete aprons in front of the garages (3 m deep, on their open sides)
APRONS = [
    ((-1784.0, -1467.4), (-1780.9, -1452.3)),   # w313004186, west side
    ((-1720.3, -1442.8), (-1710.9, -1439.7)),   # w313004215, south side
    ((-1668.7, -1419.8), (-1656.6, -1416.8)),   # w535024165, south side
    ((-1633.2, -1438.8), (-1630.2, -1430.3)),   # w535024167, west side
]

CLOTHESLINES = [
    ((-1747.5, -1522.0), (-1742.5, -1526.0)),   # blk.108 east court, by the tree
    ((-1730.0, -1509.5), (-1725.5, -1512.5)),   # between blk.108 and blk.110
    ((-1742.5, -1583.0), (-1737.5, -1585.0)),   # village lane, by tree (-1737,-1582)
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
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
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    _ribbon(m, VILLAGE, 2.5, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):                        # oil stains and patched pours
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -1732.0, -1536.0, 205),   # under the court tree (-1734,-1537)
        ("furniture/bench", -1703.0, -1513.5, 143),        # under tree (-1705,-1512)
        ("furniture/bench_iron", -1770.0, -1425.0, 90),    # blk.63 court
        ("furniture/bin_steel", -1750.0, -1508.5, 0),      # blk.108 entrance
        ("furniture/bin_steel", -1727.5, -1521.5, 40),     # blk.110 path corner
        ("furniture/bin_steel", -1706.0, -1516.0, 120),    # by the recycling point
        ("furniture/bike_rack", -1744.0, -1506.0, 90),     # near the gate (-1739,-1493)
        ("furniture/picnic_table", -1691.0, -1524.0, 30),  # east green by the parking
        ("furniture/bollard", -1774.6, -1441.5, 0),        # blk.63 path head
        ("furniture/bollard", -1775.2, -1425.2, 0),        # blk.63 path foot
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()