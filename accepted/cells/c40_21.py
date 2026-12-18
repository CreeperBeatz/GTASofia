"""Cell c40_21 (ж.к. Сухата река, west of бл.132/134/135, towers 22/23, the old
Bogoridi mahala along Стефан Богориди): worn paved walks from every stairwell of
the panel blocks to the service lane, a desire line from the playground to the
shop street, gravel front paths and two clothes lines through the old house row,
low wire garden fences, benches under the court trees.  Nothing tall near a
carriageway, nothing inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.13        # paved walk above terrain, same as ground/paths
UNPAVE_Z = 0.10      # worn gravel: above the 0.06 grass, below the pavement
SAND_Z = 0.09

# ---- paved courtyard walks (polyline, width): stairwell walks + short spurs to the lane
WALKS = [
    # бл.134 east walk, four entrances, spurs east to the service lane
    ([(6253.7, 2610.3), (6249.0, 2629.7), (6244.4, 2648.9), (6239.4, 2669.8)], 2.0),
    ([(6253.7, 2610.3), (6256.3, 2605.8)], 1.5),
    ([(6249.0, 2629.7), (6247.2, 2634.3)], 1.5),
    ([(6244.4, 2648.9), (6246.4, 2649.4)], 1.5),
    ([(6239.4, 2669.8), (6242.4, 2669.4)], 1.5),
    # бл.135 south walk, two entrances, spurs to the lane between 132 and 135
    ([(6278.2, 2669.0), (6296.0, 2673.6)], 1.8),
    ([(6278.2, 2669.0), (6273.6, 2671.4)], 1.4),
    ([(6296.0, 2673.6), (6291.6, 2677.2)], 1.4),
    # бл.132 north walk, two entrances
    ([(6270.3, 2701.6), (6288.4, 2706.2)], 1.8),
    # retail corner by Богориди: forecourt link, stopping short of the shop wall
    ([(6356.5, 2712.0), (6357.5, 2713.5)], 1.6),
]
# ---- worn gravel desire lines
GRAVEL = [
    # бл.132 court -> toward tower 23
    ([(6288.4, 2706.2), (6284.0, 2716.0), (6280.0, 2726.0)], 1.5),
    # бл.135 walk -> playground
    ([(6296.0, 2673.6), (6308.0, 2679.0), (6318.0, 2684.0)], 1.6),
    # playground -> shop street on Богориди
    ([(6318.0, 2684.0), (6334.0, 2678.0), (6348.0, 2670.0), (6355.5, 2666.5)], 1.6),
    # old house row: front lane west of the houses, parallel to Богориди
    ([(6369.5, 2602.0), (6370.0, 2612.0), (6370.5, 2628.0), (6370.0, 2644.0),
      (6369.0, 2660.0), (6368.5, 2676.0), (6369.0, 2692.0)], 1.5),
    # spurs from the lane to the house doors, stopping 1 m short of the wall
    ([(6370.0, 2612.0), (6372.6, 2612.5)], 1.0),
    ([(6370.5, 2646.0), (6374.4, 2647.0)], 1.0),
]
# ---- clothes lines in the mahala, in the yard gaps between the houses
LINES = [
    ((6376.0, 2622.0), (6381.0, 2624.0)),
    ((6377.0, 2662.0), (6382.0, 2664.0)),
]
# ---- playgrounds (mapped points): sand pit centre + radius, equipment spots
PLAYS = [
    ((6213.0, 2628.0), 2.2),      # by tower 23, under the big tree
    ((6319.0, 2685.0), 2.6),      # main court playground
]
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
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


def _sandpit(m, c, rad, r):
    g = Point(c).buffer(rad, 16)
    m.drape("sand", g, SAND_Z, 2, "#cfa877")
    for _ in range(3):                       # scattered darker sand / tyre marks
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0, rad * 0.7)
        p = Point(c[0] + d * math.cos(a), c[1] + d * math.sin(a))
        m.drape("soil", p.buffer(r.uniform(0.25, 0.6), 8), SAND_Z + 0.015, 2, "#b99a6e")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w in WALKS:
        _ribbon(m, pts, w, "paving_slab", "#c7c3b9", PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w in GRAVEL:
        _ribbon(m, pts, w, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for (c, rad) in PLAYS:
            _sandpit(m, c, rad, r)
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.03}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    def z_at(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return None
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                return float(ground(x, y)) + _DZ.get(k, 0.0)
        return float(ground(x, y)) + 0.03
    items = [
        # benches under the court trees, by the walks
        ("furniture/bench_iron", 6252.6, 2627.0, 355),    # бл.134 walk, under tree (6260,2633)
        ("furniture/bench", 6281.5, 2704.5, 100),         # бл.132 north walk
        ("furniture/bench_iron", 6313.5, 2682.5, 215),    # playground edge
        ("furniture/bench", 6372.5, 2660.0, 350),         # mahala lane by Богориди
        # bins at the walk corners and the stops people pass
        ("furniture/bin_steel", 6245.6, 2640.0, 0),       # бл.134 walk middle
        ("furniture/bin_steel", 6287.5, 2672.5, 40),      # between 132 and 135
        ("furniture/bin_steel", 6374.5, 2647.0, 0),       # mahala lane
        ("furniture/bin_steel", 6358.5, 2713.0, 90),      # retail corner
        # playgrounds from the mapped points
        ("furniture/slide", 6214.5, 2629.5, 40),
        ("furniture/swing", 6211.5, 2626.5, 200),
        ("furniture/slide", 6320.5, 2686.5, 130),
        ("furniture/swing", 6317.0, 2683.5, 300),
        ("furniture/seesaw", 6321.5, 2683.0, 20),
    ]
    for n, x, y, rot in items:
        z = z_at(x, y)
        if z is None or R.in_lane(x, y, 0.3):
            q = R.push_out(x, y, 0.6)
            if q is None:
                continue
            x, y = q
            z = float(ground(x, y)) + 0.13
        yield n, x, y, z, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()