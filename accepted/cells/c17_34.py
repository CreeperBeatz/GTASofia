"""Cell c17_34 (Triagalnika / north ж.к. Лев Толстой): worn paved ribbons along the
entrance faces of the four БС-2-63 panel slabs (бл.57/61/62/63), a connector through
the court between бл.61 and бл.62 with clothes lines and unpainted parking, concrete
aprons at the staircases, and a few benches / bins by the entrances.  Nothing tall
goes near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
APRON_Z = 0.15       # staircase apron: 2 cm above the path, no flicker
YARD_Z = 0.10        # gravel court: above the 0.06 grass

# entrance-face paths: polyline, width, material, tint  (offset ~4 m from the facades)
PATHS = [
    # blk.57, south-west face (toward the service road)
    ([(1658.5, 5325.3), (1665.2, 5344.0), (1671.8, 5362.6), (1678.5, 5381.3), (1682.7, 5393.5)], 2.0, "paving_slab", "#c6c2b8"),
    # blk.61, north face (stops at the cell edge, x <= 1802)
    ([(1801.0, 5320.6), (1790.6, 5322.3), (1774.5, 5325.0), (1758.3, 5327.8)], 2.0, "paving_slab", "#c9c5bb"),
    # blk.62, north face
    ([(1798.5, 5275.5), (1782.3, 5278.2), (1766.1, 5280.9), (1749.9, 5283.6)], 2.0, "paving_slab", "#c4c0b6"),
    # blk.63, north face + spur toward the lamp at (1736, 5244)
    ([(1791.4, 5231.1), (1775.2, 5233.8), (1759.1, 5236.5), (1742.9, 5239.2), (1735.0, 5242.5), (1731.5, 5244.2)], 2.0, "paving_slab", "#c8c4ba"),
    # connector blk.62 -> blk.61 through the court
    ([(1750.0, 5283.6), (1752.6, 5298.0), (1755.4, 5312.0), (1758.3, 5327.8)], 1.8, "paving_slab", "#c6c2b8"),
]

# gravel courts: centre, radius (the court between blk.61/62, and the strip by blk.57)
COURTS = [
    ((1776.0, 5301.0), 10.0),
    ((1791.5, 5295.0), 7.0),
    ((1666.0, 5335.0), 5.0),
]

# concrete aprons at staircases: centre x, y, half-size along, half-size across, rot deg
APRONS = [
    (1672.0, 5359.0, 2.6, 1.8, 70.5),    # blk.57 entrance
    (1679.5, 5376.5, 2.6, 1.8, 70.5),    # blk.57 entrance
    (1790.6, 5321.3, 2.6, 1.8, -9.5),    # blk.61 entrance 2
    (1766.1, 5280.1, 2.6, 1.8, -9.5),    # blk.62 entrance 3
    (1743.5, 5238.4, 2.6, 1.8, -9.5),    # blk.63 entrance 4
]

CLOTHESLINES = [
    ((1768.0, 5293.0), (1774.0, 5296.0)),   # court blk.61/62
    ((1784.0, 5305.0), (1790.0, 5302.0)),   # court blk.61/62, east
    ((1760.0, 5308.0), (1766.0, 5305.5)),   # court blk.61/62, by the connector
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


def _blob(m, c, rad, mat, tint, dz, step, r):
    """A soft gravel court with darker / lighter patches."""
    pts = []
    a0 = r.random() * 2 * math.pi
    for i in range(12):
        a = a0 + 2 * math.pi * i / 12
        rad_i = rad * (1 + 0.25 * (r.random() * 2 - 1))
        pts.append((c[0] + rad_i * math.cos(a), c[1] + rad_i * math.sin(a) * 0.8))
    m.drape(mat, shapely.Polygon(pts), dz, step, tint)
    if step < 8:
        for _ in range(3):
            cx = c[0] + r.uniform(-rad * 0.5, rad * 0.5)
            cy = c[1] + r.uniform(-rad * 0.4, rad * 0.4)
            s = r.uniform(1.0, 2.5)
            m.drape(mat, shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    dz + 0.02, 2, r.choice(DIRT_DARK + DIRT_LIGHT))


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
    if fine:
        for (c, rad) in COURTS:
            _blob(m, c, rad, "gravel", "#b7b1a1", YARD_Z, step, r)
        for (x, y, ha, hb, rot) in APRONS:
            m.box("concrete", (x, y, ground(x, y) + APRON_Z / 2), (ha * 2, hb * 2, APRON_Z),
                  rot, "#a9a59d")
            for _ in range(2):                        # oil / weather stains
                cx = x + r.uniform(-ha * 0.6, ha * 0.6)
                cy = y + r.uniform(-hb * 0.6, hb * 0.6)
                s = r.uniform(0.25, 0.6)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 1666.8, 5347.0, 160),    # blk.57 path, by the tree
        ("furniture/bench_iron", 1770.0, 5300.0, 25),     # court blk.61/62
        ("furniture/bench", 1786.0, 5320.0, 95),          # blk.61 path head
        ("furniture/bin_steel", 1678.3, 5376.3, 0),       # blk.57 entrance, 2.5 m off the facade
        ("furniture/bin_steel", 1791.8, 5322.0, 0),       # blk.61 entrance 2
        ("furniture/bin_steel", 1767.5, 5280.5, 0),       # blk.62 entrance 3
        ("furniture/bin_steel", 1744.5, 5239.0, 0),       # blk.63 entrance 4
        ("furniture/bike_rack", 1729.0, 5333.0, -20),     # shop w1049716313, corner by the road
        ("vehicles/punto", 1779.0, 5291.0, 100),          # unpainted court parking
        ("vehicles/logan", 1784.5, 5294.5, 95),
        ("vehicles/wagon", 1772.5, 5295.5, 105),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()