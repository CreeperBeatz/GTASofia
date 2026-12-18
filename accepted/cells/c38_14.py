"""Cell c38_14 (Geo Milev North / Гео Милев – север): the worn paved ribbons the
residents actually walk — through the court behind the Popova Shapka slab row,
between бл. Ил. Драгостинов 42 and бл. Попова шапка 33, along the north yard of
Георги Минчев 11-13 — plus the dirt lane between the old houses of Ил. Драгостинов
43-44, concrete aprons with oil stains in front of the two garage rows, clothes
lines strung in the courts, benches under the court trees, grey waste containers
by the block entrances, and the small terrace of the café "При Гюро" on
Иларион Драгостинов 45.  Nothing tall goes near a carriageway or into a building
footprint; every ribbon is clipped to the free ground."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.09      # dirt lane: above the 0.06 grass, below the pavement
APRON_Z = 0.13       # concrete apron, same as a pavement

# courtyard / lane ribbons: polyline, width, material, base tint
PATHS = [
    # court behind the Popova Shapka slab row (19-25 / 27 / 29), along the tree line
    ([(5802, 1331), (5814, 1333), (5826, 1336), (5836, 1339)], 2.0, "paving_slab", "#c6c2b8"),
    # spur from that court up to the Георги Минчев pavement (between бл. 8 and 14)
    ([(5826, 1336), (5829, 1344), (5831, 1352), (5833, 1360)], 1.8, "paving_slab", "#c9c5bb"),
    # court between бл. Ил. Драгостинов 42 and бл. Попова шапка 33
    ([(5886, 1282), (5890, 1288), (5894, 1294), (5898, 1298)], 1.8, "paving_slab", "#c4c0b6"),
    # north yard of бл. Георги Минчев 11-13, under the trees, to the Ил. Драгостинов corner
    ([(5870, 1384), (5884, 1388), (5898, 1392), (5912, 1394)], 2.0, "paving_slab", "#c8c4ba"),
    # court of бл. Ил. Драгостинов 46 / 47 down to the tree pocket by 45
    ([(5892, 1216), (5896, 1224), (5898, 1236), (5901, 1246)], 1.6, "paving_slab", "#c6c2b8"),
]

# unmapped dirt: village lane between the old houses (Ил. Драгостинов 43 / 44 / 41)
VILLAGE = [
    ([(5902, 1292), (5908, 1294), (5914, 1296)], 2.2, "gravel", "#c3b9a3"),
    # short dirt link in the Попова шапка 48/50/52 house cluster
    ([(5845, 1249), (5849, 1251), (5853, 1253)], 2.0, "gravel", "#c0b6a0"),
]

# concrete aprons in front of the garage rows (quad, door side)
APRONS = [
    [(5814, 1224), (5828, 1219), (5830, 1223), (5816, 1228)],    # m2582321225, south side
    [(5854, 1262), (5851, 1256), (5855, 1254), (5858, 1260)],    # w249939645, west side
    [(5975, 1374), (5988, 1369), (5990, 1373), (5977, 1378)],    # w499160254, south side
    [(5988, 1368), (5992, 1373), (6004, 1368), (6000, 1363)],    # w499160256, south side
]

# clothes lines: (p0, p1) between poles in the courts
LINES = [
    ((5809, 1331), (5815, 1333)),   # west slab court pocket, clear of the tree (5824,1332)
    ((5886, 1391), (5892, 1394)),   # north yard of бл. 11-13, clear of tree (5896,1396)
    ((5904, 1294), (5910, 1296)),   # Ил. Драгостинов 43/44 court
    ((5809, 1251), (5815, 1253)),   # Попова шапка 44Б court pocket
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


def _free(cell):
    """Cell box minus buildings (0.6 m) minus carriageway / water: where things may stand."""
    cb = cell_box(cell)
    blocked = unary_union([Polygon(b.ring).buffer(0.6) for b in D.in_cell("buildings", cell)])
    sf = surfaces(cell)
    hard = [g for mat, g in sf.items() if mat in ("carriageway", "tram_bed", "water")]
    if hard:
        blocked = unary_union([blocked] + [g.buffer(0.25) for g in hard])
    return cb.difference(blocked)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w, mat, tint in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(free)
        if g.is_empty:
            continue
        m.drape(mat, g, PAVE_Z, step, tint)
        if fine:
            n = max(2, int(LineString(pts).length / 14))
            for _ in range(n):
                p = LineString(pts).interpolate(r.random() * LineString(pts).length)
                s = r.uniform(0.9, 2.2)
                a = r.uniform(0, math.pi)
                ca, sa = math.cos(a), math.sin(a)
                q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
                     for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
                poly = shapely.Polygon(q).intersection(g)
                if poly.is_empty or poly.area < 0.4:
                    continue
                m.drape(mat, poly, PAVE_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))
    for pts, w, mat, tint in VILLAGE:
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(free)
        if g.is_empty:
            continue
        m.drape(mat, g, UNPAVE_Z, step, tint)
        if fine:
            for _ in range(2):
                p = LineString(pts).interpolate(r.random() * LineString(pts).length)
                s = r.uniform(0.8, 1.6)
                poly = shapely.box(p.x - s, p.y - s * 0.7, p.x + s, p.y + s * 0.7).intersection(g)
                if not poly.is_empty and poly.area > 0.4:
                    m.drape(mat, poly, UNPAVE_Z + 0.02, 2, r.choice(DIRT_DARK + DIRT_LIGHT))
    if fine:
        for quad in APRONS:
            g = shapely.Polygon(quad).intersection(free)
            if g.is_empty:
                continue
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            xs = [p[0] for p in quad]; ys = [p[1] for p in quad]
            for _ in range(2):                        # oil stains and patched pours
                cx = r.uniform(min(xs) + 0.4, max(xs) - 0.4)
                cy = r.uniform(min(ys) + 0.4, max(ys) - 0.4)
                s = r.uniform(0.3, 0.8)
                poly = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
                if not poly.is_empty:
                    m.drape("concrete", poly, APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in LINES:
            mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            if free.contains(Point(mid)) and not R.in_lane(*mid, margin=1.0):
                _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    free = _free(cell)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    out = [
        # benches under the court trees
        ("furniture/bench_iron", 5826.5, 1334.0, 68),    # west slab court, tree (5824,1332)
        ("furniture/bench", 5897.5, 1394.5, 96),         # north yard of бл. 11-13, tree (5896,1396)
        ("furniture/bench_iron", 5903.5, 1256.5, 40),    # tree pocket by Ил. Драгостинов 45
        ("furniture/bench", 5928.0, 1330.0, 105),        # gap between бл. 42 and 39, tree (5926,1328)
        ("furniture/bench_iron", 5962.5, 1352.5, 150),   # SE green, trees (5962,1350)
        # waste containers by the block entrances
        ("furniture/container", 5829.0, 1356.0, 20),
        ("furniture/container", 5831.5, 1358.5, 20),
        ("furniture/container_green", 5834.0, 1361.0, 20),
        ("furniture/container", 5900.5, 1300.5, 65),     # Ил. Драгостинов 42 entrance
        ("furniture/container_green", 5903.0, 1302.0, 65),
        ("furniture/bin_steel", 5884.5, 1284.0, 0),      # court between 42 and 33
        ("furniture/bin_steel", 5896.5, 1222.5, 0),      # Ил. Драгостинов 46 entrance
        ("furniture/bin_steel", 5843.5, 1249.5, 0),      # Попова шапка 44 court
        ("furniture/bin_steel", 5982.5, 1374.5, 0),      # SE garage apron
        # café terrace of "При Гюро", Иларион Драгостинов 45 (facade at 5917.6,1263.3)
        ("furniture/picnic_table", 5910.0, 1262.5, 15),
        ("furniture/picnic_table", 5910.0, 1266.0, -10),
        ("furniture/bench", 5909.5, 1264.2, 90),
    ]
    for name, x, y, rot in out:
        if not free.contains(Point(x, y)) or R.in_lane(x, y, margin=0.6):
            continue
        z = ground(x, y)
        if pav is not None and pav.contains(Point(x, y)):
            z += 0.13
        yield name, x, y, z, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()