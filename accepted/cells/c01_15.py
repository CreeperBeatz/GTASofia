"""Cell c01_15 — village edge of Krasno Selo, numbered streets 300-та/306-та.

House rows along 306-та (south) and the 302-ра row (north), the little church of
Парк Барите on 300-та, and the forest itself: worn dirt paths between the yards,
clothes lines, small fenced garden plots, and a footpath from 300-та past the
church into the wood. Nothing here touches traffic lanes or building interiors.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard/wood (both sit at 0.06): 3 cm clear
PATH_W = 1.4            # half-width of the worn ribbon
PAV_DZ = 0.13           # paved church apron
FENCE_H = 0.5
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.4, 4.6
ROW_H = 0.45
POST_H = 1.9
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn paths: (points, width multiplier)
PATHS = [
    # south row front path, house to house along 306-та
    ([(-1592, 1428), (-1580, 1430), (-1566, 1432), (-1551, 1434), (-1536, 1440)], 1.0),
    ([(-1580, 1430), (-1579, 1424)], 0.7),                       # spur to 306-та
    ([(-1551, 1434), (-1550, 1427)], 0.7),
    # warehouses to 300-та
    ([(-1570, 1447), (-1569, 1456)], 0.8),
    # 300-та -> church -> footpath into the wood (Парк Барите)
    ([(-1590, 1462), (-1592, 1478), (-1593, 1490), (-1593, 1508), (-1586, 1524), (-1576, 1540)], 0.8),
    # north row (302-ра side) lane
    ([(-1596, 1588), (-1580, 1590), (-1565, 1592), (-1550, 1594), (-1536, 1596)], 1.0),
    ([(-1560, 1592), (-1556, 1600)], 0.7),                       # into the wood, north
    # two houses at the east cell edge
    ([(-1424, 1590), (-1410, 1592), (-1403, 1594)], 0.7),
]

# clothes lines: (post_a, post_b)
LINES = [
    ((-1585, 1434), (-1578, 1435)),
    ((-1548, 1441), (-1541, 1442)),
    ((-1577, 1585), (-1570, 1586)),
]

# vegetable plots: (centre x, centre y, rotation deg)
PLOTS = [
    (-1560, 1440.5, 4), (-1556, 1441, 4),
    (-1545, 1443.5, 10),
    (-1588, 1584, 0),
]

# church apron: paved strip on the south side of the church, clipped to open ground
APRON = SBox(-1601, 1488, -1586, 1494)


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads and parking."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return not R.in_lane(x, y)


def _open_ground(sf):
    """Everything a path may be laid on: yard, grass and wood, minus hard surfaces."""
    gs = [sf[k] for k in ("yard", "grass", "wood") if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(gs) if gs else shapely.Polygon()
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps"):
        if sf.get(k) is not None and not sf[k].is_empty:
            g = g.difference(sf[k])
    shapely.prepare(g)
    return g


def build(cell, m, lod):
    sf = surfaces(cell)
    open_g = _open_ground(sf)
    if open_g.is_empty:
        return
    r = rng(cell, "village")

    # ---- worn dirt paths and the footpath into the forest
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
        worn = line.intersection(open_g)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.5 else "soil"
        tint = None if r.random() < 0.5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    # ---- paved apron in front of the church
    apr = APRON.intersection(open_g)
    if not apr.is_empty and apr.area > 6:
        m.drape("paving", apr, PAV_DZ, 4 if lod == 0 else 8, "#c4bfae")

    if lod:                       # lod 1: paths only
        return

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb) in LINES:
        if not all(_clear_of(sf, x, y, .3) for x, y in ((xa, ya), (xb, yb))):
            continue
        for x, y in ((xa, ya), (xb, yb)):
            z = ground(x, y)
            m.tube("wood", [(x, y, z), (x, y, z + POST_H)], .045, 6, "#8a7458")
        z0 = ground(xa, ya) + WIRE_Z; z1 = ground(xb, yb) + WIRE_Z
        zm = (z0 + z1) / 2 - SAG
        m.tube("metal_dark", [(xa, ya, z0), ((xa + xb) / 2, (ya + yb) / 2, zm), (xb, yb, z1)],
               WIRE_R, 4, "#5c5f63", caps=False)

    # ---- small fenced vegetable plots behind the houses
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2),
                                       rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if not rect.within(open_g):                          # fully on open ground
            continue
        if any(shapely.intersects(sf[k], rect) for k in ("building", "carriageway", "parking", "pavement")
               if sf.get(k) is not None and not sf[k].is_empty):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
                ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
                 (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        ztop = ground(cx, cy) + .12          # above the worn-dirt drape, never coplanar
        m.polygon("soil", ring, ztop, color="#8a7458")
        for i in range(4):                                   # fence boards
            p, q = ring[i], ring[(i + 1) % 4]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("wood", (mx, my, ztop + FENCE_H / 2 - .05), (L, FENCE_T, FENCE_H),
                  rot=ang, color="#9a8265", bottom=False)
        nrow = 2 + int(r.random() * 2)
        for i in range(nrow):
            dy = -PLOT_L / 2 + (i + .5) * PLOT_L / nrow
            x0, y0 = cx + ca * (-PLOT_W / 2 + .5) - sa * dy, cy + sa * (-PLOT_W / 2 + .5) + ca * dy
            x1, y1 = cx + ca * (PLOT_W / 2 - .5) - sa * dy, cy + sa * (PLOT_W / 2 - .5) + ca * dy
            L = math.hypot(x1 - x0, y1 - y0)
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            tint = (None, "#e8ecd8", "#f2f0dc")[int(r.random() * 3)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + ROW_H / 2 + .01), (L, .4 + .1 * r.random(), ROW_H),
                  rot=ang, color=tint, bottom=False)


# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", -1598.0, 1496.0, 0, 0.95),        # church, facing the apron
    ("furniture/bench", -1589.0, 1509.0, 180, 0.95),
    ("furniture/bin_steel", -1592.0, 1494.0, 0, 1.0),
    ("furniture/info_board", -1586.0, 1474.0, 250, 1.0),   # forest path entrance, 300-та
    ("furniture/picnic_table", -1578.0, 1532.0, 25, 1.0), # clearing on the footpath
    ("furniture/bin_steel", -1576.5, 1534.5, 0, 1.0),
    ("furniture/bench", -1560.0, 1593.0, 180, 0.95),      # north row
    ("furniture/bollard", -1569.0, 1456.5, 0, 1.0),       # warehouse gate, 300-та
    ("trees/shrub", -1580.0, 1418.5, 0, 1.0),             # hedge along 306-та
    ("trees/shrub", -1570.0, 1419.5, 0, 0.9),
    ("trees/shrub", -1560.0, 1421.5, 0, 1.0),
    ("trees/fruit", -1588.0, 1437.0, 0, 0.9),             # garden trees
    ("trees/fruit", -1544.0, 1439.5, 0, 1.0),
    ("trees/fruit", -1577.0, 1585.0, 0, 0.85),
]


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot, sc in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        z = ground(x, y)
        g = sf.get("yard")
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            z += 0.06                                          # stands on the yard, not the dirt
        yield name, x, y, z, rot, sc