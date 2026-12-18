"""Cell c02_16 — village lanes between Георги Папанчев / 318-та, the two small
hospitals on the forest road (349-та loop) and the Парк Барите edge in the north.

Worn dirt lanes between the house rows, paved hospital approaches, a clothes
line or two, small garden plots and benches where people actually sit.
Nothing here touches traffic lanes or building interiors.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard/wood (both sit at 0.06): 3 cm clear
PAV_DZ = 0.13           # paved hospital approaches
PATH_W = 1.4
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
    # lane east of Георги Папанчев, house to house
    ([(-1312, 1720), (-1310, 1738), (-1312, 1755), (-1314, 1762)], 1.0),
    ([(-1310, 1738), (-1302, 1740)], 0.7),
    # lane west of Георги Папанчев (the 1748-1795 row)
    ([(-1344, 1755), (-1350, 1770), (-1355, 1785), (-1360, 1795)], 1.0),
    ([(-1350, 1770), (-1358, 1768)], 0.7),
    # south row along 318-та / w1308956337
    ([(-1270, 1748), (-1255, 1760), (-1240, 1772), (-1222, 1785)], 1.0),
    ([(-1240, 1772), (-1232, 1768)], 0.7),
    # forest service road (w425206971): footpath parallel to it into the wood
    ([(-1272, 1691), (-1252, 1681), (-1232, 1671), (-1212, 1663)], 0.8),
]

# paved hospital approaches from the 349-та service loop
PAVED = [
    ([(-1340, 1660), (-1344, 1667), (-1346, 1671)], 1.6),     # to w167323501
    ([(-1316, 1662), (-1308, 1674), (-1305, 1682)], 1.6),     # to w425206940
]

# clothes lines: (post_a, post_b)
LINES = [
    ((-1305, 1745), (-1298, 1745.5)),
    ((-1352, 1772), (-1346, 1772.5)),
    ((-1236, 1778), (-1229, 1778.5)),
]

# vegetable plots: (centre x, centre y, rotation deg)
PLOTS = [
    (-1247, 1745, 15), (-1243, 1746.5, 15),
    (-1216, 1780, -20),
    (-1300, 1757, 8),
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

    # ---- worn dirt paths and the footpath along the forest road
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
        worn = line.intersection(open_g)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.5 else "soil"
        tint = None if r.random() < 0.5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    # ---- paved approaches to the two clinics
    for pts, wm in PAVED:
        line = LineString(pts).buffer(wm, cap_style=2, join_style=2)
        pav = line.intersection(open_g)
        if pav.is_empty or pav.area < 4:
            continue
        m.drape("paving", pav, PAV_DZ, 4 if lod == 0 else 8, "#c4bfae")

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

    # ---- small fenced vegetable plots
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2),
                                       rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if not rect.within(open_g):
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
    ("furniture/bench", -1341.0, 1670.0, 200, 0.95),        # clinic 1, by the approach
    ("furniture/bin_steel", -1343.5, 1668.0, 0, 1.0),
    ("furniture/bench", -1310.0, 1684.0, 160, 0.95),        # clinic 2
    ("furniture/bin_steel", -1307.5, 1683.0, 0, 1.0),
    ("furniture/bollard", -1341.5, 1661.5, 0, 1.0),         # guard the approaches
    ("furniture/bollard", -1338.0, 1660.5, 0, 1.0),
    ("furniture/bench", -1334.5, 1757.0, 250, 0.95),        # by the Pekarna / Magasin
    ("furniture/bin_steel", -1336.0, 1757.5, 0, 1.0),
    ("furniture/bench", -1327.0, 1750.0, 270, 0.95),        # Папанчев lane
    ("furniture/bin_steel", -1328.5, 1751.0, 0, 1.0),
    ("furniture/info_board", -1271.0, 1690.0, 250, 1.0),    # forest road entrance
    ("furniture/picnic_table", -1240.0, 1674.0, 30, 1.0),   # wood edge
    ("furniture/container_green", -1338.0, 1650.0, 12, 1.0),  # industrial yard w167324142
    ("furniture/bin_steel", -1345.0, 1652.0, 0, 1.0),
    ("trees/shrub", -1330.0, 1768.0, 0, 1.0),
    ("trees/shrub", -1215.0, 1788.0, 0, 0.9),
    ("trees/fruit", -1302.0, 1748.0, 0, 0.9),
    ("trees/fruit", -1244.0, 1770.0, 0, 1.0),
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