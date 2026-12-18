"""c03_13: the garden pockets between бул. Никола Мушанов and the workshops.

Old village houses with small yards survive between the new retail and the fuel
station: worn dirt paths between the gates, clotheslines strung between poles,
 vegetable patches behind the houses and a few more fruit trees.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO
from props.trees import NOMINAL

BOX = None


def _forbid(cell, margin=.3):
    """Lane and building footprints exactly as the checker sees them, plus a margin."""
    bx = D.cells[cell]["bounds"]; near = SBox(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                              if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane.buffer(margin), hs.buffer(margin)


def _safe(g, lane, hs):
    """Clip a candidate shape to the cell, out of lanes and out of buildings."""
    q = g.intersection(SBox(*D.cells["c03_13"]["bounds"]))
    if q.is_empty: return None
    for f in (lane, hs):
        if shapely.intersects(f, q): q = q.difference(f)
    return q if (not q.is_empty and q.area > .5) else None


def _path(pts, w, lane, hs, mat="soil"):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    q = _safe(g, lane, hs)
    return q


def _clothesline(m, p, q, lane, hs, r):
    """Two wooden poles with a sagging wire and a couple of hung cloths."""
    zs = [ground(*p), ground(*q)]
    for (a, z) in ((p, zs[0]), (q, zs[1])):
        if lane.contains(Point(*a)) or hs.contains(Point(*a)): return
    m.tube("wood", [(*p, zs[0] - .1), (*p, zs[0] + 2.1)], .05, 6)
    m.tube("wood", [(*q, zs[1] - .1), (*q, zs[1] + 2.1)], .05, 6)
    top = min(zs[0], zs[1]) + 2.0
    n = 6
    wire = [(p[0] + (q[0] - p[0]) * t / n, p[1] + (q[1] - p[1]) * t / n, top - .25 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal_dark", wire, .016, 4)
    for i in range(2):
        t = r.uniform(.25, .7); L = r.uniform(.8, 1.15)
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t; z = top - .25 * math.sin(math.pi * t)
        dx, dy = (q[0] - p[0]), (q[1] - p[1]); L2 = math.hypot(dx, dy) or 1; dx, dy = dx / L2 * .28, dy / L2 * .28
        c = r.choice(["#c9c2b2", "#8d99a6", "#b0562e", "#5b6770", "#d9c9a8"])
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z - L), (x - dx, y - dy, z - L), color=c)
        m.quad("fabric", (x + dx, y + dy, z), (x - dx, y - dy, z), (x - dx, y - dy, z - L), (x + dx, y + dy, z - L), color=c)


def build(cell, m, lod):
    global BOX
    lane, hs = _forbid(cell)
    r = rng(cell, "pocket")
    step = 4 if lod == 0 else 8

    # worn dirt paths through the two garden pockets
    paths = [
        [(-1174, 1016), (-1162, 1024), (-1150, 1030), (-1143, 1034)],     # w447099720 -> m7 yard
        [(-1160, 1030), (-1155, 1040), (-1148, 1048)],
        [(-1140, 1096), (-1128, 1088), (-1118, 1078), (-1110, 1064)],     # pocket B between the shops
        [(-1104, 1052), (-1096, 1046)],
        [(-1156, 1120), (-1148, 1126), (-1140, 1132)],                    # w498940559 side yard
    ]
    for pts in paths:
        q = _path(pts, 1.9 if lod == 0 else 2.4, lane, hs)
        if q is not None: m.drape("soil", q, .09, step)

    # vegetable patches behind the houses
    for (x0, y0, x1, y1) in [(-1168, 1038, -1160, 1046), (-1153, 1033, -1146, 1040), (-1130, 1102, -1122, 1108), (-1143, 1090, -1136, 1096)]:
        q = _safe(SBox(x0, y0, x1, y1), lane, hs)
        if q is not None:
            m.drape("soil", q, .10, step)
            if lod == 0 and q.geom_type == "Polygon":                     # rows of greens
                x0, y0, x1, y1 = q.bounds
                for v in np.arange(y0 + .5, y1 - .3, .8):
                    m.box("grass", ((x0 + x1) / 2, v, ground((x0 + x1) / 2, v) + .09), (x1 - x0 - .4, .3, .18), color="#4a5d3a")

    # clotheslines in the pockets
    if lod == 0:
        _clothesline(m, (-1166, 1033), (-1156, 1036), lane, hs, r)
        _clothesline(m, (-1124, 1054), (-1114, 1051), lane, hs, r)
        _clothesline(m, (-1152, 1122), (-1144, 1128), lane, hs, r)


def place(cell):
    lane, hs = _forbid(cell)
    r = rng(cell, "tree")
    spots = [(-1163, 1036, "fruit", 4.6), (-1150, 1044, "maple", 8), (-1158, 1028, "thuja", 3.4),
             (-1136, 1048, "fruit", 5), (-1128, 1058, "maple", 9), (-1140, 1092, "fruit", 4.2),
             (-1131, 1097, "ash_b", 10), (-1098, 1048, "thuja", 4.4), (-1147, 1128, "maple", 7.5),
             (-1104, 1057, "fruit", 4.8)]
    for x, y, n, h in spots:
        if lane.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        yield "trees/" + n, x, y, ground(x, y), r.uniform(0, 360), h / NOMINAL[n][0]