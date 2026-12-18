"""Cell c08_21 (ЖК Запад / Разсадника-Коньовица edge): the village of small houses
south of tower 65 with its dirt lane and clothes lines, the picnic corner by the
kiosk, and entrance pads at the tower's south door.  The shop row and blk.55
already have mapped pavements, so nothing is paved over them here."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.08      # village dirt lane: above the 0.06 grass, below the pavement

# the village lane between the houses: polyline, width, material, base tint
VILLAGE = [(-47, 2631), (-40, 2630), (-33, 2631), (-26, 2636), (-20, 2643), (-14, 2648), (-10, 2652)]

# entrance pads: x, y, radius (tower 65 south door; the west doors have pavements)
PADS = [
    (-171.5, 2644.3, 1.8),
]

# clothes lines strung between poles in the gaps of the village
CLOTHESLINES = [
    ((-31, 2662.5), (-25, 2662.5)),
    ((-17, 2666), (-11, 2667)),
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
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _ribbon(m, VILLAGE, 2.5, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for x, y, rad in PADS:
            m.drape("concrete", Point(x, y).buffer(rad, resolution=10), PAVE_Z, 4, "#b3aea2")
            m.drape("concrete", Point(x + 0.4, y - 0.3).buffer(rad * 0.45, resolution=8),
                    PAVE_Z + 0.02, 2, "#9d998f")
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", -69.0, 2784.0, 180),     # blk.55 north side, by Серет
        ("furniture/bench", -21.0, 2776.0, 180),
        ("furniture/bin_steel", -102.0, 2779.0, 0),
        ("furniture/bin_steel", -192.5, 2679.6, 0),  # tower 65 west entrance
        ("furniture/bin_steel", -194.3, 2647.7, 0),  # tower 65 south-west door
        ("furniture/bench", -197.0, 2694.0, 90),     # by the tower / restaurant lane
        ("furniture/picnic_table", -186.0, 2724.0, 20),   # restaurant terrace corner
        ("furniture/picnic_table", -181.0, 2726.0, 70),
        ("furniture/bin_steel", -184.0, 2722.0, 0),
        ("furniture/picnic_table", -183.0, 2768.0, 15),   # kiosk picnic corner
        ("furniture/picnic_table", -179.0, 2769.0, 65),
        ("furniture/bin_steel", -177.0, 2766.0, 0),
        ("furniture/bench", -186.0, 2767.0, 200),
        ("furniture/bin_steel", -93.0, 2697.0, 0),   # shop row pavements
        ("furniture/bin_steel", -70.0, 2682.0, 0),
        ("furniture/bin_steel", -50.0, 2680.0, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()