"""Cell c12_-4 (Manastirski livadi south-west edge): the worn paved court between
bl.159 and the houses on the west of Луи Айер, the gravel yard in front of the two
industrial sheds on Айер 62, concrete aprons at the house doors and a few clothes
lines strung in the yards.  Nothing tall near a carriageway, nothing in a footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as RO

PAVE_Z = 0.12      # worn ribbon over yard/soil: above the 0.06 grass, below the 0.2 lane rule
APRON_Z = 0.12     # concrete pour at a door or a gate
SLAB_Z = 0.15      # new slabs laid over an existing pavement (0.13)

# worn ribbons: polyline, width, material, base tint
PATHS = [
    # west court: from the Айер pavement past bl.159 south to the service road
    ([(757.0, -2366.0), (756.5, -2352.0), (756.0, -2338.0), (754.0, -2322.0), (752.5, -2308.0), (752.0, -2296.0)],
     2.2, "paving_slab", "#c7c3b9"),
    # gravel across the court to the industrial gate on Айер 62
    ([(752.0, -2296.0), (756.0, -2290.0), (762.0, -2272.0), (765.0, -2263.0)], 2.0, "gravel", "#b4afa3"),
]

# concrete aprons: (x0, y0, x1, y1)  -- two opposite corners
APRONS = [
    (752, -2264, 780, -2260),    # Айер 62 industrial, south side
    (758, -2236, 776, -2232),    # the one-floor shed north of it
    (734, -2362, 750, -2358),    # bl.159 south entrance
    (778, -2334, 782, -2328),    # Айер 101
    (789, -2292, 793, -2288),    # Айер 95
    (791, -2263, 795, -2259),    # Айер 91
    (770, -2212, 774, -2206),    # Айер 60
]

CLOTHESLINES = [
    ((774.0, -2306.0), (777.2, -2300.4)),   # court between the two semis
    ((784.0, -2246.0), (777.7, -2244.3)),   # yard of the Айер 85 row
    ((786.0, -2359.0), (783.0, -2353.8)),   # north yard by the trees
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#a8a49a", "#9e9a90")
DIRT_LIGHT = ("#c4c0b4", "#ccc8bc")

SFDZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "yard": .06, "grass": .06,
        "wood": .06, "bare": .05, "soil": .05, "gravel": .04, "parking": .0, "carriageway": .0}


def _sur(cell):
    s = getattr(_sur, "c", None)
    if s is None or s[0] != cell:
        _sur.c = (cell, surfaces(cell))
    return _sur.c[1]


def _z(cell, x, y, dflt=.06):
    for k, dz in SFDZ.items():
        g = _sur(cell).get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + dflt


def _foot(cell):
    f = getattr(_foot, "c", None)
    bx = D.cells[cell]["bounds"]
    near = shapely.box(bx[0] - 5, bx[1] - 5, bx[2] + 5, bx[3] + 5)
    if f is None or f[0] != cell:
        _foot.c = (cell, [Polygon(b.ring) for b in D.buildings
                          if Polygon(b.ring).intersects(near)])
    return _foot.c[1]


def _free(cell, x, y):
    if RO.in_lane(x, y, .4):
        return False
    p = Point(x, y)
    return not any(g.covers(p) for g in _foot(cell))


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
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine,
                (PATCH_DARK + PATCH_LIGHT) if mat == "paving_slab" else (DIRT_DARK + DIRT_LIGHT))
    if fine:
        for (x0, y0, x1, y1) in APRONS:
            g = shapely.box(x0, y0, x1, y1)
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):                        # oil stains and patched pours
                cx = r.uniform(x0 + 0.4, x1 - 0.4)
                cy = r.uniform(y0 + 0.4, y1 - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 765.0, -2356.0, 5),     # west pavement, by the tree (764,-2356)
        ("furniture/bench", 793.5, -2236.0, 10),         # yard by the tree (794,-2236)
        ("furniture/bin_steel", 750.0, -2344.0, 0),      # bl.159 entrance side
        ("furniture/bin_steel", 766.0, -2262.5, 0),      # industrial gate, on the apron
        ("furniture/bollard", 756.0, -2290.5, 0),        # court, south of the service road
        ("furniture/bollard", 757.5, -2367.5, 0),        # head of the west court path
    ):
        if not _free(cell, x, y):
            continue
        yield n, x, y, _z(cell, x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()