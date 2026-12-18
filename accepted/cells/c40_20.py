"""Cell c40_20 (ж.к. Сухата река, between бл. Ботевградско шосе / the tram bed,
Йосиф Ковачев and Плакалница: бл.51, бл.32, бл.33, the old mahala of small
houses between them, the bus stop by Ботевградско шосе): paved front walks at
the three panel blocks, a worn gravel lane through the mahala with a clothes
line, gravel desire lines from the bus stop and the playground, a concrete
apron at the bus stop, benches and bins by the walks.  Nothing tall near a
carriageway, nothing inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.16        # paved walk above terrain, 2-3 cm over the mapped pavement
UNPAVE_Z = 0.10      # worn gravel: above grass, below the pavement
SAND_Z = 0.09

# ---- paved walks (polyline, width): front walks at the panel blocks
WALKS = [
    # бл.51 north walk, four stairwells, along Йосиф Ковачев
    ([(6282.9, 2491.3), (6300.8, 2495.5), (6320.2, 2500.1), (6339.3, 2504.6)], 2.0),
    # бл.33 north walk, three stairwells, under Плакалница
    ([(6200.1, 2556.0), (6220.1, 2560.9), (6240.4, 2566.0)], 1.8),
    # бл.32 north walk, three stairwells
    ([(6281.7, 2564.9), (6302.6, 2569.5), (6323.4, 2574.1)], 1.8),
    ([(6323.4, 2574.1), (6331.0, 2572.0), (6337.0, 2569.0)], 1.4),   # spur to the house door
    # bus stop apron by Ботевградско шосе
    ([(6244.0, 2426.5), (6251.0, 2428.0)], 3.0),
]
# ---- worn gravel desire lines
GRAVEL = [
    # бл.33 walk -> playground
    ([(6240.4, 2566.0), (6241.0, 2550.0), (6241.5, 2538.0)], 1.4),
    # bus stop -> round the L-shaped block -> бл.51 walk
    ([(6250.0, 2431.0), (6258.0, 2444.0), (6264.0, 2458.0), (6270.0, 2472.0),
      (6276.0, 2484.0), (6281.0, 2492.0), (6282.9, 2491.3)], 1.4),
    # mahala lane between the small houses, north to the бл.32 walk
    ([(6291.0, 2505.0), (6291.0, 2518.0), (6292.0, 2530.0), (6296.0, 2540.0),
      (6298.0, 2550.0), (6292.0, 2558.0), (6284.0, 2563.0)], 1.5),
]
# ---- playgrounds (mapped points): sand pit centre + radius
PLAYS = [
    ((6241.0, 2533.0), 2.2),
]
# ---- clothes lines in the mahala (p0, p1)
LINES = [
    ((6295.0, 2542.0), (6300.0, 2544.0)),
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
        # benches by the walks and the playground
        ("furniture/bench", 6244.8, 2536.2, 20),          # playground edge, facing it
        ("furniture/bench_iron", 6241.8, 2565.8, 160),    # blk33 walk east end
        ("furniture/bench", 6303.0, 2571.0, 190),         # blk32 walk, court side
        # bins where the walks cross and the stops people pass
        ("furniture/bin_steel", 6242.2, 2539.5, 0),       # playground spur
        ("furniture/bin_steel", 6284.0, 2492.8, 0),       # blk51 walk west end
        ("furniture/bin_steel", 6338.5, 2505.5, 0),       # blk51 walk east end
        ("furniture/bin_steel", 6292.5, 2536.0, 0),       # mahala lane
        # playground from the mapped point
        ("furniture/slide", 6242.8, 2534.8, 130),
        ("furniture/swing", 6239.2, 2531.6, 210),
        ("furniture/seesaw", 6242.6, 2530.6, 30),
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