"""Cell c44_-8 (Младост 1, blk. 57/58/62/63/67 along Сто усмивки, ДГ №189 "Сто усмивки",
the kiosk row and the long blk.67 slab): worn paving ribbons where the residents actually
walk between the stairwell entrances and the mapped footways, a dirt shortcut through the
north green by the playground, concrete aprons in front of the kiosk / service row,
clothes lines strung in the courts, transformer huts, and benches + bins under the trees
that the point list leaves bare."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
APRON_Z = 0.11       # concrete apron, just above the yard
UNPAVE_Z = 0.08      # dirt / gravel shortcut over the 0.06 grass

# worn paved ribbons: polyline, width, material, base tint
PATHS = [
    # blk.57 south court: from the footway at the west end along the stairwell face to the service road
    ([(7032, -3146), (7044, -3152), (7056, -3160), (7068, -3168)], 2.0, "paving_slab", "#c6c2b8"),
    # blk.58 court, joining the steps that are mapped at (7040,-3128)
    ([(7020, -3135), (7030, -3140), (7040, -3146)], 1.8, "paving_slab", "#c9c5bb"),
    # blk.67 (w436785976) court down to the service road
    ([(7140, -3148), (7140, -3156), (7138, -3164)], 1.8, "paving_slab", "#c4c0b6"),
    # north green between blk.62 / 63 and the kindergarten: the diagonal people cut across
    ([(7006, -3070), (7022, -3063), (7040, -3060), (7060, -3063)], 2.0, "paving_slab", "#c8c4ba"),
    # from the north green down between blk.63 and the kindergarten yard
    ([(7046, -3092), (7050, -3078), (7052, -3064)], 1.6, "paving_slab", "#c5c1b7"),
    # in front of the kindergarten gate (north side, where the bike rack and bollards are)
    ([(7106, -3022), (7130, -3021), (7154, -3022)], 2.0, "paving_slab", "#cbc7bd"),
]
# dirt shortcut through the green, west of the playground
DIRT = ([(7004, -3082), (7006, -3070), (7010, -3060), (7016, -3052)], 2.2, "gravel", "#c3b9a3")

# concrete aprons in front of the kiosk (w339326988) and the service row (w339326994)
APRONS = [
    ((7101.0, -3171.5), (7113.0, -3168.0)),
    ((7118.0, -3170.5), (7136.0, -3167.0)),
]

CLOTHESLINES = [
    ((7027.0, -3140.0), (7033.0, -3140.0)),   # blk.57/58 court, west of the slab
    ((7030.0, -3066.0), (7036.5, -3068.0)),   # north green, by the trees
    ((7146.0, -3152.0), (7151.0, -3155.0)),   # blk.67 court
]

# transformer huts (КТП): small grey boxes the district puts in every court
HUTS = [
    (7024.0, -3152.0, 20),    # between blk.57 and blk.58
    (7063.0, -3047.0, -35),   # north green, east of the playground
    (7148.0, -3163.0, 15),    # blk.67 court
]

FABRIC = ("#8a8172", "#767e86", "#84786c", "#68746c", "#7c6f67", "#948e80")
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
    """A 2.4 x 1.4 x 2.0 m transformer hut: concrete plinth, grey metal box, two vent louvres."""
    gz = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    m.box("concrete", (*P(0, 0), gz + 0.12), (2.6, 1.6, 0.24), rot)
    m.box("metal", (*P(0, 0), gz + 1.15), (2.4, 1.4, 1.9), rot, color="#8d9194")
    for u in (-0.7, 0.7):                                   # louvres on the long face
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
    _ribbon(m, DIRT[0], DIRT[1], DIRT[2], DIRT[3], UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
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
        ("furniture/bench_iron", 7046.6, -3175.2, 205),    # under the tree (7047.7,-3176.5)
        ("furniture/bench_iron", 7029.0, -3163.4, 25),     # under tree (7027.9,-3164.6)
        ("furniture/bench", 7018.6, -3169.2, 60),          # under the big tree (7017.4,-3170.3)
        ("furniture/bench_iron", 7037.8, -3069.0, 15),     # north green, under tree (7036.8,-3070.1)
        ("furniture/bench_iron", 7047.9, -3074.8, 340),    # north green, under tree (7046.9,-3075.9)
        ("furniture/bench", 7084.2, -3147.0, 100),         # blk.67 court, under tree (7083.1,-3148)
        ("furniture/bin_steel", 7055.0, -3164.0, 0),       # blk.57 stairwell head
        ("furniture/bin_steel", 7030.5, -3141.0, 40),      # blk.58 court corner
        ("furniture/bin_steel", 7041.0, -3061.0, 90),      # north green path corner
        ("furniture/bike_rack", 7106.0, -3021.0, 90),      # kindergarten gate, north side
        ("furniture/bollard", 7103.0, -3021.0, 0),         # kindergarten path head
        ("furniture/bollard", 7105.5, -3021.0, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()