"""Cell c35_-25 (Simeonovo East, forest edge under Vitosha): a worn gravel path
linking the garage block, the lone cottage in the trees and the two hillside
villas by the service track; a concrete apron in front of the garages; paved
strips along the apartment slab's road side; a clothes line strung in the gap
between the two east villas.  Nothing tall stands in a lane or in a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # paved surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # forest dirt path: above the 0.06 grass, below the pavement
APRON_Z = 0.13       # concrete apron, same as a pavement

# worn forest paths: polyline, width, material, tint
PATHS = [
    ([(5313.9, -6416.0), (5316.5, -6430.0), (5318.0, -6445.0), (5319.5, -6460.0),
      (5320.5, -6475.0), (5321.0, -6483.5)], 2.2, "gravel", "#c3b9a3"),   # garages -> lone cottage
    ([(5327.0, -6486.8), (5335.0, -6483.0), (5350.0, -6481.0), (5365.0, -6480.0),
      (5378.0, -6479.5), (5384.5, -6483.0)], 2.0, "gravel", "#c5bba5"),   # cottage -> west villa
    ([(5386.0, -6478.0), (5388.0, -6470.0), (5390.2, -6462.5)], 1.6, "gravel", "#c3b9a3"),   # spur to the north villa
]

# paved strips along the apartment slab's road side, 2.6 m out from the walls
STRIPS = [
    ([(5199.9, -6517.8), (5214.8, -6532.7)], 2.8),
    ([(5209.3, -6538.1), (5223.0, -6551.9)], 2.8),
]

# concrete apron on the garage block's long SW side
# (wall 5310.3,-6418.1 -> 5319.0,-6431.6, outward normal -0.84,-0.55)
APRON = [(5310.1, -6418.2), (5318.8, -6431.7), (5315.1, -6434.1), (5306.4, -6420.6)]

CLOTHESLINES = [
    ((5389.5, -6475.5), (5396.5, -6468.5)),   # gap between the two east villas, clear of the service track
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
    r = rng(cell, "hillside")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    for pts, w in STRIPS:
        _ribbon(m, pts, w, "paving_slab", "#c6c2b8", PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        g = shapely.Polygon(APRON)
        m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
        for _ in range(2):                            # oil stains and patched pours
            cx = r.uniform(5307.0, 5317.0)
            cy = r.uniform(-6433.0, -6419.0)
            s = r.uniform(0.3, 0.8)
            m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/bin_steel", 5213.0, -6529.0, 20, 0.13),    # by the apartment walk strip
        ("furniture/bin_steel", 5326.0, -6484.5, -30, 0.0),    # lone cottage, by the path
        ("furniture/bench", 5390.5, -6473.0, 10, 0.0),         # gap between the two east villas
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()