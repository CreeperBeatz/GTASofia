"""c12_38 — Nadezhda 2 West, the old village core where Христо Силянов meets Ломско шосе.
The map gives houses, shops and streets but no life between them. This adds what a
village quarter keeps on its own ground: worn dirt paths cut across the south field,
plank and wire garden fences around the back yards, clothes lines with laundry,
raised vegetable beds, tyre planters, a transformer hut, fruit trees and shrubs in
the gardens, benches and bins on the pavement, and the fast-food terrace in front of
"My Picnic" (w632418163) on the Чудомир corner.

lod 0: everything. lod 1: only the worn paths (cheap, still read from 300 m). lod 2: nothing.
Nothing stands in a traffic lane or inside a building: every spot is guarded by free().
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c12_38"
SF = None
BP = None
BX = None

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .02, "wood": .06, "playground": .06, "flowerbed": .06}
_BLOCK = ("building", "carriageway", "tram_bed", "water")


def _prep():
    global SF, BP, BX
    if SF is None:
        SF = surfaces(CELL)
        BP = shapely.union_all([b.poly() for b in D.in_cell("buildings", CELL)])
        BX = cell_box(CELL)


def cls(x, y):
    """surface class at a point (building, carriageway, pavement, grass, yard, ...)"""
    pt = Point(x, y)
    for k, g in SF.items():
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.covers(pt):
                return k
    return None


def free(x, y, gap=.9, pad=True):
    """May something stand here: inside the cell, out of the traffic lanes, clear of buildings."""
    _prep()
    if not (BX.bounds[0] + 1 < x < BX.bounds[2] - 1 and BX.bounds[1] + 1 < y < BX.bounds[3] - 1):
        return False
    if R.in_lane(x, y, .45):
        return False
    if pad and BP.distance(Point(x, y)) < gap:
        return False
    return True


def zpad(x, y):
    c = cls(x, y)
    return ground(x, y) + (_DZ.get(c, 0.0) if c and c not in _BLOCK else 0.0)


# ------------------------------------------------------------------ small builders

def dpath(m, pts, w, mat="gravel", dz=.02, color=None):
    """A worn path: flat strip draped on the terrain."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2, color)


def fence(m, a, b, r, kind="plank"):
    """Garden fence a->b: plank (horizontal boards on posts) or 3-wire on concrete posts."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.hypot(*(b - a)))
    if L < 1.2:
        return
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    n = max(2, round(L / 2.4))
    WOOD = ["#8a7355", "#96805f", "#7d6a4e", "#a08a66", "#6f5f47"]
    wc = r.choice(WOOD)
    pts = []
    for i in range(n + 1):
        p = a + (b - a) * (i / n)
        if not free(p[0], p[1], .8, pad=False) and cls(p[0], p[1]) in _BLOCK:
            return                                    # the line runs into a road or a wall
        z = ground(p[0], p[1])
        m.box("wood", (p[0], p[1], z + .7), (.09, .09, 1.5), ang, r.choice(WOOD), bottom=False)
        pts.append((p, z))
    if kind == "plank":
        for i in range(n):
            (p0, z0), (p1, z1) = pts[i], pts[i + 1]
            mid, zm, seg = (p0 + p1) / 2, (z0 + z1) / 2, float(np.hypot(*(p1 - p0)))
            for v in (.45, .8, 1.15):
                m.box("wood", (mid[0], mid[1], zm + v), (seg + .06, .035, .2), ang, wc, bottom=False)
    else:
        for i in range(n):
            (p0, z0), (p1, z1) = pts[i], pts[i + 1]
            for v in (.5, .9, 1.3):
                m.tube("metal_dark", [(p0[0], p0[1], z0 + v), (p1[0], p1[1], z1 + v)], .012, 4)


def clothesline(m, a, b, r):
    """Two steel poles with a wire and a few pieces of laundry."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not free(*a) or not free(*b):
        return
    za, zb = ground(*a), ground(*b)
    h = 2.15
    for p, z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + h)], .035, 5, "#565a5e")
    mid = (a + b) / 2
    m.tube("metal_dark", [(a[0], a[1], za + h), (mid[0], mid[1], (za + zb) / 2 + h - .1),
                          (b[0], b[1], zb + h)], .016, 4, "#3c4045")
    L = float(np.hypot(*(b - a)))
    n = max(2, int(L / 1.0))
    CL = ["#e8e4da", "#c9d4dd", "#d8b9b2", "#b9c4a8", "#e3d9c2", "#c4ccd8", "#ddd3c0"]
    for i in range(n):
        if r.random() < .18:
            continue
        t = (i + .5) / n
        p = a + (b - a) * t
        sag = .1 * (1 - abs(2 * t - 1))
        z = za + (zb - za) * t + h - .05 - sag
        wd, hg = r.uniform(.55, .95), r.uniform(.6, .95)
        m.box("fabric", (p[0], p[1], z - hg / 2), (wd, .03, hg), r.uniform(0, 180), r.choice(CL), bottom=False)


def bed(m, x, y, w, d, r):
    """Raised vegetable bed: wood frame, soil, rows of greens."""
    if not free(x, y, 1.1):
        return
    z = ground(x, y)
    ang = r.uniform(-10, 10)
    t, fw = .07, "#8a7355"
    for sx, sy, ox, oy in ((w, t, 0, -d / 2 + t / 2), (w, t, 0, d / 2 - t / 2),
                           (t, d, -w / 2 + t / 2, 0), (t, d, w / 2 - t / 2, 0)):
        c = math.cos(math.radians(ang))
        s = math.sin(math.radians(ang))
        m.box("wood", (x + ox * c - oy * s, y + ox * s + oy * c, z + .13), (sx, sy, .26), ang, fw, bottom=False)
    m.box("soil", (x, y, z + .1), (w - .16, d - .16, .2), ang, "#6b5a44", bottom=False)
    rows = max(2, int(d / .45))
    for i in range(rows):
        oy = -d / 2 + .3 + i * (d - .6) / max(1, rows - 1)
        c = math.cos(math.radians(ang))
        s = math.sin(math.radians(ang))
        m.box("grass", (x - oy * s, y + oy * c, z + .24), (w - .35, .2, .14), ang, "#77853f", bottom=False)


def tyres(m, x, y, r, n=2):
    """Stacked black tyres as planters."""
    if not free(x, y, .9):
        return
    z = ground(x, y)
    for i in range(n):
        m.revolve("rubber", [(0, .11 + i * .22), (.34, .11 + i * .22), (.36, .17 + i * .22), (.34, .23 + i * .22), (0, .23 + i * .22)],
                  (x + r.uniform(-.05, .05), y + r.uniform(-.05, .05), z), 10, "#2b2b2d", smooth=False)


def transformer(m, x, y, rot, r):
    """Grey-green metal hut with a concrete pad — the village transformer."""
    if not free(x, y, 1.2):
        return
    z = ground(x, y)
    m.box("concrete", (x, y, z + .09), (1.8, 1.2, .18), rot, "#a9a49a", bottom=False)
    m.box("metal", (x, y, z + 1.0), (1.5, .95, 1.65), rot, "#8e9a92", bottom=False)
    m.box("metal_dark", (x, y, z + 1.87), (1.62, 1.07, .1), rot, "#5d666c", bottom=False)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for k in (-1, 1):
        m.box("metal_dark", (x + k * .5 * c, y + k * .5 * s, z + .8), (.34, 1.0, .5), rot, "#6e7a74", bottom=False)


def parasol(m, x, y, z, color):
    m.tube("metal_dark", [(x, y, z), (x, y, z + 2.3)], .03, 5, "#4c4f52")
    apex = (x, y, z + 2.44)
    for i in range(8):
        a0, a1 = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
        m.tri("fabric", [apex, (x + 1.25 * math.cos(a0), y + 1.25 * math.sin(a0), z + 2.12),
                         (x + 1.25 * math.cos(a1), y + 1.25 * math.sin(a1), z + 2.12)], color=color)


def fasttable(m, x, y, z, r):
    """Small round cafe table with two stools."""
    m.tube("metal_dark", [(x, y, z), (x, y, z + .72)], .035, 5)
    m.revolve("plastic", [(0, .72), (.36, .74), (.36, .78), (0, .78)], (x, y, z), 10, "#c9c2b0", smooth=False)
    for k in range(2):
        a = r.uniform(0, 2 * math.pi)
        sx, sy = x + .62 * math.cos(a), y + .62 * math.sin(a)
        m.tube("metal_dark", [(sx, sy, z), (sx, sy, z + .44)], .1, 6, "#7d8288")


# ------------------------------------------------------------------ the cell

def build(cell, m, lod):
    if cell != CELL:
        return
    _prep()
    r = rng(CELL, "life")
    if lod >= 2:
        return

    # ---- worn paths (also at lod 1): dz .05 stays under the 0.2 m check threshold,
    # wide and tan enough to read as dirt against the grass
    dpath(m, [(668, 6023.5), (655, 6022.5), (642, 6024.5), (630, 6028.5), (618, 6028.5)], 2.0, "gravel", .09, "#c6b48e")
    dpath(m, [(668, 6023.5), (671, 6026.5)], 1.6, "gravel", .09, "#c6b48e")
    dpath(m, [(655, 6022.5), (656.5, 6019.5)], 1.2, "gravel", .09, "#c6b48e")
    if lod >= 1:
        return

    dpath(m, [(652, 6148), (655, 6153), (658.5, 6157.5)], 1.2, "soil", .09, "#c2b189")
    dpath(m, [(630, 6150), (634, 6146), (636, 6142)], 1.2, "soil", .09, "#c2b189")
    dpath(m, [(693.5, 6136.5), (696, 6142), (699, 6145.5)], 1.2, "gravel", .09, "#c6b48e")

    # ---- village gardens: fences, clothes lines, beds, tyres
    fence(m, (653.5, 6159.5), (662, 6160.5), r, "plank")
    clothesline(m, (656, 6156.5), (662.5, 6157.5), r)
    bed(m, 658.5, 6160.8, 2.4, 1.2, r)
    fence(m, (699, 6159), (704.5, 6160), r, "wire")
    fence(m, (628, 6147.5), (633, 6148.5), r, "plank")
    bed(m, 630, 6150.3, 2.4, 1.2, r)
    tyres(m, 632.6, 6148.8, r)
    clothesline(m, (650, 6103.5), (655.5, 6104.2), r)
    fence(m, (672, 6158.5), (678, 6159.5), r, "plank")
    bed(m, 675, 6160.8, 2.2, 1.1, r)
    tyres(m, 620.5, 6027.2, r, 1)

    # ---- transformer huts at the edges of the built-up ground
    transformer(m, 628, 6142, 35, r)
    transformer(m, 612.5, 6031.5, 118, r)

    # ---- fast-food terrace in the yard recess west of "My Picnic" (w632418163),
    # by the corner where Ломско шосе bends; the parasols must keep clear of the lane
    for tx, ty, col in ((701.0, 6030.9, "#9a503a"), (703.6, 6032.3, "#4a6470")):
        if free(tx, ty, .8) and cls(tx, ty) in ("pavement", "path_paved", "yard"):
            z = zpad(tx, ty)
            fasttable(m, tx, ty, z, r)
            parasol(m, tx, ty, z, col)


def place(cell):
    if cell != CELL:
        return
    _prep()
    r = rng(CELL, "props")

    def put(name, x, y, rot, scale=1.0, gap=.9, dz=None):
        if not free(x, y, gap):
            return
        z = ground(x, y) + (_DZ.get(cls(x, y), 0.0) if dz is None else dz)
        yield name, x, y, z, rot, scale

    # benches: one on the south field path, one under the trees by the village street,
    # one by the shop row
    yield from put("furniture/bench_iron", 631.5, 6027.8, 190)
    yield from put("furniture/bench_iron", 652, 6023.4, 180)
    yield from put("furniture/bench", 695.5, 6141, 130)
    yield from put("furniture/bench_iron", 645.5, 6124.2, 25)

    # picnic table by the trees north of the village
    yield from put("furniture/picnic_table", 697.5, 6144.5, 40)

    # bins: shop row, south bus stop, village corner, tree pocket
    yield from put("furniture/bin_steel", 646, 6125.5, 0, gap=.8)
    yield from put("furniture/bin_steel", 672, 6026.2, 0, gap=.6)
    yield from put("furniture/bin_stone", 628.5, 6149.5, 0)
    yield from put("furniture/bin_steel", 694, 6139, 0)

    # fruit trees and shrubs in the gardens
    for x, y, h in ((652.4, 6155.4, 5.2), (702, 6161.2, 5.8), (631.2, 6151.8, 5.0),
                    (676.5, 6157.8, 5.4), (649, 6128.5, 4.6)):
        yield from put("trees/fruit", x, y, r.uniform(0, 360), h / 5.5)
    for x, y in ((653.2, 6161), (703.6, 6158.6), (629.4, 6146.8), (660.8, 6155.4)):
        yield from put("trees/shrub", x, y, r.uniform(0, 360), r.uniform(.85, 1.15))

    # bollards: car wash apron and the north-west parking entrance
    for x, y in ((624, 6011), (611.5, 6010.2), (625.6, 6175.2), (629.4, 6177.8)):
        yield from put("furniture/bollard", x, y, 0, gap=.7)