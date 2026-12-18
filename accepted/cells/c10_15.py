"""Cell c10_15 (ж.к. Сердика бл.3-6, the 1960 textile school, the old houses along
Хайдут Велко / Незнаен воин, the depot sheds by Гюешево): worn slab ribbons through
the courts of the panel blocks, village gravel between the house gardens and the
lane, the school forecourt, a concrete apron by the depot, and two clotheslines
strung in the house courts. Nothing tall near a carriageway, nothing in a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # slab path above terrain, same as ground/paths
VILLAGE_Z = 0.10     # dirt lane: above the yard, below the pavement
APRON_Z = 0.13

# worn slab ribbons through the block courts: polyline, width, tint.
# Each runs along the OUTSIDE of a building face (2.1-2.6 m off the wall), not
# through the block interiors, so the paths are actually visible.
COURTS = [
    # бл.3, along the north-west face towards бул. Инж. Иван Иванов
    ([(276.3, 1574.3), (249.9, 1552.8)], 2.0, "#c7c3b9"),
    # бл.4, along the south-west face, towards the service lane
    ([(281.3, 1496.2), (316.9, 1464.0)], 2.0, "#c9c5bb"),
    # бл.5, along the north-west face towards Гюешево
    ([(346.8, 1487.7), (381.1, 1512.1)], 2.0, "#c5c1b7"),
    # бл.6, court between the north-west side and Незнаен воин
    ([(361.5, 1583.5), (381.0, 1599.5)], 1.8, "#c8c4ba"),
    # school: worn strip across the open ground between the school and бл.4
    ([(284.2, 1479.7), (264.2, 1497.7)], 2.4, "#cbc7bd"),
]

# village gravel between the houses and the mapped lane (Незнаен воин / Хайдут Велко)
VILLAGE = [
    # parallel to the service lane w146982632, ~5.5 m south of its centre line
    ([(325.9, 1554.9), (318.0, 1549.3), (303.9, 1539.4)], 2.2),
    ([(398.0, 1529.0), (380.0, 1541.0), (362.0, 1552.0)], 2.2),
]

CLOTHESLINES = [
    ((296.5, 1553.5), (302.5, 1549.5)),   # court south of the house at (300,1558)
    ((358.0, 1570.0), (364.0, 1567.0)),   # court between бл.6-side houses and the sheds
]

# concrete apron along the depot's north-west face (w167324736), 2.4 m off the wall
APRONS = [((369.7, 1403.8), (344.8, 1438.2))]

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
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in (0, 1, 2))
        top1 = tuple(top0[k] + (b[k] - top0[k]) * 0.55 for k in (0, 1, 2))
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
    for pts, w, tint in COURTS:
        _ribbon(m, pts, w, "paving_slab", tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w in VILLAGE:
        _ribbon(m, pts, w, "gravel", "#c3b9a3", VILLAGE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = LineString([(x0, y0), (x1, y1)]).buffer(2.6, cap_style=1, join_style=1)
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(3):                        # oil stains and patched pours
                line = LineString([(x0, y0), (x1, y1)])
                p = line.interpolate(r.random() * line.length)
                s = r.uniform(0.4, 1.0)
                m.drape("concrete", shapely.box(p.x - s, p.y - s * 0.7, p.x + s, p.y + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/bench_iron", 300.0, 1481.0, 215, PAVE_Z),   # бл.4 court, on the ribbon
        ("furniture/bench", 263.9, 1562.6, 35, PAVE_Z),         # бл.3 court, on the ribbon
        ("furniture/bin_steel", 315.5, 1463.0, 0, PAVE_Z),      # бл.4 stair 2
        ("furniture/bin_steel", 380.5, 1512.5, 40, PAVE_Z),     # бл.5 stair 1
        ("furniture/bin_steel", 381.0, 1578.0, 0, PAVE_Z),      # бл.6 stair
        ("furniture/bike_rack", 272.0, 1477.0, 90, PAVE_Z),     # school yard, open ground
        ("furniture/bin_steel", 288.0, 1475.0, 0, PAVE_Z),      # school service-road corner
        ("furniture/bench_iron", 304.5, 1538.5, 118, VILLAGE_Z),  # village bench by the gravel
        ("furniture/bin_steel", 366.0, 1548.0, 0, VILLAGE_Z),   # end of the village lane
        ("furniture/bollard", 218.5, 1418.5, 0, PAVE_Z),        # gap between school and institute
        ("furniture/bollard", 284.8, 1465.2, 0, PAVE_Z),        # school gate by the zigzag tip
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()