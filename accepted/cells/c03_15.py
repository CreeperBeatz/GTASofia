"""Cell c03_15 — the light-industrial fringe east of the city: workshops, a
transport depot and the last village houses by the old service road.

Gravel yard paths worn between the halls, a couple of containers and bins in the
yard, a dirt lane and small garden by the two houses, benches at the road end.
Nothing here touches traffic lanes or building interiors.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn gravel over yard/wood (both sit at 0.06): 3 cm clear
PATH_W = 1.6            # half-width: yard paths are wider than village footpaths
FENCE_H = 0.5
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.4, 4.6
ROW_H = 0.45
POST_H = 1.9
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn yard paths: (points, width multiplier)
PATHS = [
    # workshop row: shed -> big hall -> transport depot
    ([(-1040, 1440), (-1030, 1452), (-1029, 1468), (-1027, 1483)], 1.0),
    ([(-1030, 1468), (-1018, 1474), (-1010, 1478)], 0.8),
    # from the office / south road into the yard
    ([(-1089, 1412), (-1078, 1424), (-1060, 1434), (-1044, 1440)], 0.9),
    # village lane by the two houses, to the service road stub
    ([(-1023, 1505), (-1013, 1506), (-1004, 1504)], 0.8),
    ([(-1013, 1506), (-1014, 1511)], 0.7),
]

# clothes lines: (post_a, post_b)
LINES = [
    ((-1017, 1509), (-1011, 1509.5)),
]

# vegetable plots: (centre x, centre y, rotation deg)
PLOTS = [
    (-1019, 1512, -6),
    (-1015, 1512.5, -6),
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
    r = rng(cell, "yard")

    # ---- worn gravel paths between the halls and down the village lane
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2)
        worn = line.intersection(open_g)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.7 else "soil"
        tint = None if r.random() < 0.5 else "#c9c2b4"
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only
        return

    # ---- clothes line by the houses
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
        ztop = ground(cx, cy) + .12          # above the gravel drape, never coplanar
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
    ("furniture/container", -1031.0, 1467.0, 12, 1.0),      # workshop yard
    ("furniture/container_green", -1027.5, 1469.5, -8, 1.0),
    ("furniture/bin_steel", -1026.0, 1445.0, 0, 1.0),
    ("furniture/bin_steel", -1024.0, 1483.0, 0, 1.0),
    ("furniture/bench", -1010.0, 1499.0, 180, 0.95),        # road end, by the houses
    ("furniture/bollard", -1003.5, 1497.5, 0, 1.0),         # yard gate off the stub
    ("furniture/bollard", -1003.0, 1500.5, 0, 1.0),
    ("trees/shrub", -1008.0, 1500.5, 0, 1.0),
    ("trees/shrub", -1012.0, 1500.0, 0, 0.9),
    ("trees/fruit", -1021.0, 1511.0, 0, 0.9),               # garden tree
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