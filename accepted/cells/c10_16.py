"""Cell c10_16 (бл.1-2, the 1950s houses of Освобождение / Ташкови ливади, the район
office, the hospital, the riverside park): gravel walks through the park and along the
Владайска река bank, the village gravel of Ташкови ливади, a paved forecourt with the
three flagpoles in front of the район office, and the hospital entrance path.
Cars, trees, lamps, the four mapped benches and the containers are placed by their own
modules; this file adds what OSM does not map."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13
VILLAGE_Z = 0.10     # gravel: above the yard, below the pavement

# gravel walks: park arms, the river bank, the village lanes of Ташкови ливади
WALKS = [
    ([(217.8, 1600.0), (232.0, 1612.0), (258.0, 1634.0), (284.0, 1656.0)], 2.0),  # park, SE arm (starts at the cell edge)
    ([(230.0, 1636.0), (214.0, 1654.0), (204.0, 1666.0)], 1.8),                   # park, NW arm
    ([(210.0, 1608.0), (300.0, 1682.0), (395.0, 1740.0)], 1.8),                   # river bank walk
    ([(205.7, 1775.5), (223.6, 1762.7), (243.2, 1748.9)], 2.2),                 # village, north side
    ([(200.0, 1764.0), (215.0, 1754.0), (232.0, 1742.0)], 2.0),                 # village, south side
]

# paved: the район office forecourt -- a strip along its north-east wall, set back
# from the service-road bend at (265.2,1735.1) -- and the hospital entrance path.
# (The old 5 m-wide forecourt ribbon crossed that bend; this one keeps every corner
#  >= 1.9 m from the road centre line.)
PLAZA = [(268.23, 1734.09), (278.47, 1740.35), (277.42, 1742.06), (266.96, 1735.87)]
PAVED = [
    ([(289.0, 1727.0), (296.0, 1732.0), (303.0, 1738.0)], 2.2, "#c8c4ba"),   # hospital path
]

CLOTHESLINES = [
    ((202.0, 1781.0), (207.0, 1778.0)),   # garden of the house at (208,1789)
    ((200.0, 1739.0), (205.0, 1736.5)),   # garden of Ташкови ливади 3
]

# the three flagpoles in front of the район office, standing on the forecourt strip
FLAGPOLES = [(268.2, 1735.5), (268.8, 1735.8), (267.6, 1735.2)]
FLAG_H = 8.5          # pole height, m
FLAG = ("#e8e6e0", "#2f7d4f", "#b03a30")   # white / green / red, muted a little

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _gravel(m, pts, w, dz, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("gravel", g, dz, step, "#c3b9a3")
    if not patches:
        return
    for _ in range(max(2, int(line.length / 18))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("gravel", poly, dz + 0.02, 2, r.choice(DIRT_DARK + DIRT_LIGHT))


def _paving(m, pts, w, tint, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("paving_slab", g, PAVE_Z, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape("paving_slab", poly, PAVE_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


def _flagpole(m, x, y, rot, r):
    g = ground(x, y)
    m.tube("metal", [(x, y, g - 0.05), (x, y, g + FLAG_H)], 0.06, 8, "#b9bcbe")
    m.box("concrete", (x, y, g + 0.1), (0.5, 0.5, 0.3), color="#9a9c9e")
    # the flag: three horizontal bands hanging from the top, a slight fold
    wdt, hgt = 1.5, 1.0
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    top = g + FLAG_H - 0.15
    for i, col in enumerate(FLAG):
        z1 = top - i * hgt / 3.0
        z0 = z1 - hgt / 3.0
        for sgn in (1, -1):
            ox, oy = -sa * 0.012 * sgn, ca * 0.012 * sgn
            m.quad("fabric",
                   (x + ox, y + oy, z1),
                   (x + wdt * ca + ox, y + wdt * sa + oy, z1 - 0.06),
                   (x + wdt * ca + ox, y + wdt * sa + oy, z0 - 0.06),
                   (x + ox, y + oy, z0), col)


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
        for off in (0.015, -0.015):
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
    r = rng(cell, "park")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w in WALKS:
        _gravel(m, pts, w, VILLAGE_Z, step, r, fine)
    plaza = shapely.Polygon(PLAZA)
    m.drape("paving_slab", plaza, PAVE_Z, step, "#cbc7bd")
    for pts, w, tint in PAVED:
        _paving(m, pts, w, tint, step, r, fine)
    if fine:
        edge = LineString(PLAZA + [PLAZA[0]])
        for _ in range(3):                        # patched pours in the plaza
            p = edge.interpolate(r.random() * edge.length)
            s = r.uniform(0.7, 1.4)
            poly = shapely.box(p.x - s, p.y - s * 0.7, p.x + s, p.y + s * 0.7).intersection(plaza)
            if not poly.is_empty and poly.area > 0.3:
                m.drape("paving_slab", poly, PAVE_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))
        for i, (x, y) in enumerate(FLAGPOLES):
            _flagpole(m, x, y, 205 + i * 3, r)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        # park: benches towards the river, a table under the trees
        ("furniture/bench_iron", 236.0, 1616.0, 135, VILLAGE_Z),
        ("furniture/bench_iron", 262.0, 1638.0, 135, VILLAGE_Z),
        ("furniture/picnic_table", 272.0, 1646.0, 45, VILLAGE_Z),
        ("furniture/bin_steel", 238.0, 1619.0, 0, VILLAGE_Z),
        ("furniture/bin_steel", 286.0, 1658.0, 0, VILLAGE_Z),
        # river bank walk
        ("furniture/bench", 300.0, 1684.0, 135, VILLAGE_Z),
        # район office, by the entrance corner between the two wings
        ("furniture/bench_iron", 292.0, 1726.0, 305, PAVE_Z),
        ("furniture/drinking_fountain", 295.0, 1728.0, 130, PAVE_Z),
        ("furniture/bin_steel", 296.0, 1730.0, 0, PAVE_Z),
        # hospital entrance
        ("furniture/bench_iron", 299.0, 1741.0, 210, PAVE_Z),
        ("furniture/bin_steel", 302.0, 1740.0, 0, PAVE_Z),
        # village lanes
        ("furniture/bench", 212.0, 1772.0, 55, VILLAGE_Z),
        ("furniture/bin_steel", 244.0, 1749.0, 0, VILLAGE_Z),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()