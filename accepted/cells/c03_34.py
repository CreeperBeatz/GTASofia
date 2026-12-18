"""Cell c03_34 (Moderno predgradie Southwest): a worn dirt footpath through the
big village wood at the SW, a dirt spur from the pavement into the small pocket
park between Цветница and Черни Дрин, two worn dirt crosses through the church
garden, concrete service pads on the open (yard) sides of the four garage rows,
and the benches / bins / clothes lines / fruit trees this kind of quarter
collects.  Nothing tall goes near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Polygon
from ks import ground, rng

PAVE_Z = 0.13        # concrete pad, same as a pavement
UNPAVE_Z = 0.10      # worn dirt: above the 0.06 grass / wood, below the pavement

# worn dirt footpaths: polyline, width, material, base tint
PATHS = [
    # village wood: from the Черни Дrin footway end north into the wood
    ([(-1120, 5220), (-1128, 5235), (-1140, 5248), (-1148, 5262), (-1140, 5275), (-1134, 5281)], 1.6),
    # spur from the pavement into the pocket park between the two roads
    ([(-1075, 5221), (-1072, 5212), (-1065, 5206)], 1.5),
    # church garden: two worn crosses, garden -> pavement strip
    ([(-1137, 5326), (-1145, 5315), (-1152, 5307)], 1.4),
    ([(-1136, 5328), (-1132, 5336), (-1126, 5344), (-1118, 5352)], 1.4),
]
DIRT = "#b9ad94"
DIRT_DARK = ("#a89c86", "#9d998f")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

# concrete service pads on the open yard sides of the garage rows
# (door sides face the carriageway here, so no apron there - it would stand in a lane)
APRONS = [
    [(-1003.12, 5229.03), (-1011.78, 5233.68), (-1010.60, 5235.88), (-1001.94, 5231.23)],  # w529266896 NW side
    [(-1009.12, 5236.58), (-1014.08, 5239.42), (-1013.04, 5241.12), (-1008.08, 5238.29)],  # w529266742 N side
    [(-1048.87, 5325.01), (-1050.23, 5335.39), (-1047.75, 5335.72), (-1046.39, 5325.33)],  # w529266940 E side
    [(-1198.80, 5365.00), (-1193.20, 5361.20), (-1193.49, 5359.54), (-1199.92, 5363.34)],  # w519167022 SW side
]
APRON = "#a9a59d"
STAIN = ("#8f8b83", "#b6b2aa")

CLOTHESLINES = [
    ((-1158.0, 5356.0), (-1153.5, 5356.0)),   # yard north of the church garden
    ((-1075.0, 5372.0), (-1071.8, 5375.2)),   # yard behind the north row
    ((-1187.0, 5362.0), (-1182.5, 5362.0)),   # grass by the garage, Антон Кецкаров side
    ((-1044.0, 5368.0), (-1039.5, 5368.0)),   # grass behind the north row
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, r, patches, patch_cols):
    """A worn dirt path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("soil", g, UNPAVE_Z, 4, DIRT)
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
        m.drape("soil", poly, UNPAVE_Z + 0.02, 2, r.choice(patch_cols))


def _apron(m, quad, r):
    g = Polygon(quad)
    m.drape("concrete", g, PAVE_Z, 8, APRON)
    for _ in range(2):                        # oil stains and patched pours
        cx, cy = r.uniform(0, 1), r.uniform(0, 1)
        x = quad[0][0] + (quad[2][0] - quad[0][0]) * cx + (quad[1][0] - quad[0][0]) * cy
        y = quad[0][1] + (quad[2][1] - quad[0][1]) * cx + (quad[1][1] - quad[0][1]) * cy
        s = r.uniform(0.3, 0.8)
        m.drape("concrete", shapely.box(x - s, y - s * 0.7, x + s, y + s * 0.7),
                PAVE_Z + 0.02, 2, r.choice(STAIN))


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
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.45 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        ring = [top0, top1, bot1, bot0]
        for off, order in ((0.015, (0, 1, 2, 3)), (-0.015, (0, 3, 2, 1))):
            # two faces 3 cm apart, opposite windings so both sides see the cloth
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (ring[order[0]][0] + ox, ring[order[0]][1] + oy, ring[order[0]][2]),
                   (ring[order[1]][0] + ox, ring[order[1]][1] + oy, ring[order[1]][2]),
                   (ring[order[2]][0] + ox, ring[order[2]][1] + oy, ring[order[2]][2]),
                   (ring[order[3]][0] + ox, ring[order[3]][1] + oy, ring[order[3]][2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "paths")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w in PATHS:
        _ribbon(m, pts, w, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for quad in APRONS:
            _apron(m, quad, r)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -1128.0, 5262.0, 250),   # wood path bend, faces the path
        ("furniture/bench", -1072.0, 5210.0, 45),         # pocket park, by the spur
        ("furniture/bench", -1068.0, 5212.0, 60),         # pocket park, second bench
        ("furniture/bench_iron", -1130.0, 5338.0, 150),   # church garden, on the pavement
        ("furniture/bin_steel", -1146.0, 5240.0, 0),      # wood path
        ("furniture/bin_steel", -1075.0, 5218.0, 0),      # pocket park
        ("furniture/bin_steel", -1010.0, 5235.0, 0),      # garage yard, Цветница
    ):
        yield n, x, y, float(ground(x, y)), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()
    for x, y in ((-1176.0, 5368.0), (-1146.0, 5358.0), (-1044.0, 5378.0), (-1035.0, 5308.0)):
        yield "trees/fruit", x, y, float(ground(x, y)), r.uniform(0, 360), r.uniform(0.85, 1.15)
    for i, (x, y) in enumerate(((-1131.0, 5330.0), (-1124.0, 5327.0),
                                (-1140.0, 5322.0), (-1146.0, 5313.0),   # along garden path C
                                (-1133.0, 5332.0), (-1127.0, 5341.0),   # along garden path D
                                (-1070.0, 5214.0), (-1067.0, 5209.0), (-1077.0, 5216.0))):  # park spur
        yield "trees/shrub_b" if i % 2 else "trees/shrub", x, y, float(ground(x, y)) + 0.02, r.uniform(0, 360), r.uniform(0.8, 1.3)