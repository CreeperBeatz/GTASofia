"""Cell c02_33 — Moderno predgradie, southwest: village-suburb yards.

Adds the worn everyday layer the map data does not carry: dirt paths worn
through the house yards of the north village rows, clothes lines strung
between the houses and their outbuildings, small fenced vegetable plots in
the bigger yards, and benches / bins / shrubs where people actually sit
(kindergarten path, corner shops). Nothing here touches traffic lanes or the
inside of buildings; every item is checked against the surface map.
"""
import math

import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard (yard sits at 0.06): 3 cm clear
PATH_W = 1.4            # half-width of the worn ribbon
FENCE_H = 0.5           # low vegetable plot fence: crops must show over it
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.4, 4.6
ROW_H = 0.45            # crop rows inside the plots
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn paths through the yards: (points, width multiplier)
PATHS = [
    # north village rows (Връх Манжо side): along the house line y~5185
    ([(-1392, 5186), (-1372, 5189), (-1356, 5186), (-1343, 5191), (-1330, 5188), (-1316, 5186)], 1.0),
    ([(-1356, 5186), (-1352, 5172), (-1349, 5160)], 0.7),
    ([(-1330, 5188), (-1327, 5174), (-1322, 5162)], 0.7),
    # west strip between the two house rows
    ([(-1394, 5152), (-1388, 5138), (-1382, 5124), (-1377, 5108)], 0.9),
    # west yard around the garages and Красино 2
    ([(-1396, 5060), (-1382, 5063), (-1366, 5069), (-1353, 5076), (-1346, 5086)], 0.8),
    # central yard towards the 1960 house
    ([(-1331, 5060), (-1321, 5070), (-1311, 5080), (-1302, 5087)], 0.8),
    # south yard between the 1950s-70s houses
    ([(-1331, 5010), (-1319, 5016), (-1306, 5021), (-1296, 5030)], 0.9),
    ([(-1319, 5016), (-1316, 5030), (-1313, 5040)], 0.7),
    # north-east yard below бл. 4
    ([(-1252, 5156), (-1240, 5161), (-1229, 5168), (-1219, 5173)], 0.8),
    # small yard east of the kindergarten
    ([(-1247, 5006), (-1240, 5008), (-1234, 5010)], 0.7),
]

# clothes lines: (post_a, post_b, n_posts)
LINES = [
    ((-1363, 5182), (-1356, 5181), 2),
    ((-1345, 5192), (-1337, 5193), 2),
    ((-1377, 5160), (-1369, 5158), 2),
    ((-1328, 5166), (-1320, 5164), 2),
    ((-1390, 5146), (-1383, 5144), 2),
    ((-1368, 5070), (-1360, 5068), 2),
    ((-1309, 5084), (-1301, 5082), 2),
    ((-1317, 5033), (-1309, 5031), 2),
]

# vegetable plots: (centre x, centre y, rotation deg) — kept only if clear
PLOTS = [
    (-1361, 5176, 0), (-1352, 5167, 0),
    (-1333, 5181, 0), (-1326, 5172, 0),
    (-1386, 5141, 0), (-1379, 5129, 0),
    (-1323, 5014, 0), (-1316, 5007, 0),
    (-1302, 5090, 90),
    (-1372, 5057, 0),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    # kindergarten path (ДГ №198 „Косе Босе")
    ("furniture/bench", -1243.0, 5009.0, 250, 0.95),
    ("furniture/bench", -1249.0, 5022.0, 200, 0.95),
    ("furniture/bin_steel", -1238.0, 5013.0, 0, 1.0),
    # corner shops and restaurant
    ("furniture/bin_steel", -1379.0, 5122.0, 0, 1.0),
    ("furniture/bin_steel", -1349.0, 5138.0, 0, 1.0),
    ("furniture/bin_steel", -1378.0, 5106.0, 0, 1.0),
    # village yards
    ("furniture/bench", -1348.0, 5187.0, 180, 0.95),
    ("furniture/bench", -1321.0, 5187.0, 180, 0.95),
    ("trees/shrub", -1247.0, 5148.0, 0, 1.0),
    ("trees/shrub", -1233.0, 5151.0, 0, 0.85),
    ("trees/shrub", -1291.0, 5046.0, 0, 1.0),
    ("trees/fruit", -1367.0, 5171.0, 0, 0.9),
    ("trees/fruit", -1339.0, 5177.0, 0, 0.9),
    ("trees/fruit", -1383.0, 5054.0, 0, 0.9),
    ("trees/fruit", -1311.0, 5029.0, 0, 0.9),
]


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads and parking."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def build(cell, m, lod):
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None or yard.is_empty:
        return
    r = rng(cell, "courtyards")

    # ---- worn dirt paths, draped 3 cm over the yard
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
        worn = line.intersection(yard)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.5 else "soil"
        tint = None if r.random() < 0.5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb), n in LINES:
        if not all(_clear_of(sf, x, y, .3) for x, y in ((xa, ya), (xb, yb))):
            continue
        ts = [i / (n - 1) for i in range(n)] if n > 1 else [0.0, 1.0]
        posts = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in ts]
        for x, y in posts:
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        for i in range(len(posts) - 1):
            x0, y0 = posts[i]; x1, y1 = posts[i + 1]
            z0 = ground(x0, y0) + WIRE_Z; z1 = ground(x1, y1) + WIRE_Z
            zm = (z0 + z1) / 2 - SAG
            m.tube("metal_dark", [(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, zm), (x1, y1, z1)],
                   WIRE_R, 4, "#5c5f63", caps=False)

    # ---- small fenced vegetable plots in the bigger yards
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2),
                                       rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if not yard.contains(rect):
            continue
        if any(shapely.intersects(sf[k], rect) for k in ("building", "carriageway", "parking", "pavement")
               if sf.get(k) is not None and not sf[k].is_empty):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        zs = [ground(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
              ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
               (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        ztop = max(zs) + .09          # soil 3 cm over the yard drape, never coplanar
        ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
                ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
                 (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        m.polygon("soil", ring, ztop, color="#8a7458")
        for i in range(4):                                   # fence boards
            p, q = ring[i], ring[(i + 1) % 4]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("wood", (mx, my, ztop + FENCE_H / 2 - .05), (L, FENCE_T, FENCE_H),
                  rot=ang, color="#9a8265", bottom=False)
        nrow = 2 + int(r.random() * 3)                       # 2-4 crop rows per plot
        for i in range(nrow):
            dy = -PLOT_L / 2 + (i + .5) * PLOT_L / nrow      # never hugging the fence
            x0, y0 = cx + ca * (-PLOT_W / 2 + .5) - sa * dy, cy + sa * (-PLOT_W / 2 + .5) + ca * dy
            x1, y1 = cx + ca * (PLOT_W / 2 - .5) - sa * dy, cy + sa * (PLOT_W / 2 - .5) + ca * dy
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            # natural grass green, lightened a touch so rows read as crops not hedges
            tint = (None, "#e8ecd8", "#f2f0dc")[int(r.random() * 3)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + ROW_H / 2 + .01), (L, .4 + .1 * r.random(), ROW_H),
                  rot=ang, color=tint, bottom=False)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot, sc in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        g = sf.get("yard")
        z = ground(x, y)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            z += 0.06                                          # stands on the yard, not the dirt
        yield name, x, y, z, rot, sc
