"""c57_-24: wooded slope on the east side of Самоковско шосе. Two farm tracks run through the
trees; on the east edge an old village row along "Малина" street (houses from 1948 to 2009) and a
warehouse. The generic modules draw the wood, the tracks and the houses but leave the dirt and
the yards bare, so this file adds: worn dirt branches from the main track to the house doors and
the warehouse, gravel pads that settle the warehouse and the old house, a bench and a picnic
table at the trail head where the track leaves the wood, and a clothes line in the 1948 house's
yard.
Heights: grass/wood underneath is 0.06, so worn dirt sits at 0.10, gravel at 0.12.
"""
import math
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, surfaces

SOIL_DZ = 0.10          # worn dirt across grass/wood
PAD_DZ = 0.12           # gravel settling pads

WAREHOUSE = (9782.68, -6214.52)   # w436635107
OLD_HOUSE = (9645.84, -6203.24)   # w436635087, year 1948

# worn dirt: main track end -> warehouse, track -> the Малина houses, branch to the old house
PATHS = [
    ([(9722.9, -6232.4), (9740.0, -6226.0), (9760.0, -6219.0), (9776.0, -6215.0)], 1.6),
    ([(9740.0, -6226.0), (9755.0, -6240.0), (9770.0, -6250.0), (9780.0, -6252.0)], 1.4),
    ([(9770.0, -6250.0), (9782.0, -6248.0)], 1.1),
    ([(9612.8, -6377.2), (9620.0, -6360.0), (9630.0, -6340.0)], 1.2),
    ([(9630.0, -6340.0), (9612.0, -6300.0), (9607.0, -6260.0), (9610.0, -6236.0)], 1.3),
    ([(9610.0, -6236.0), (9625.0, -6220.0), (9640.0, -6208.0), (9645.0, -6204.0)], 1.2),
]


def _strip(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2)


def _keep_out(cell):
    sf = surfaces(cell)
    return unary_union([sf[k] for k in ("building", "carriageway", "water") if k in sf])


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    out = _keep_out(cell)
    soil = unary_union([_strip(pts, w) for pts, w in PATHS]).difference(out.buffer(0.3))
    if not soil.is_empty:
        m.drape("soil", soil, SOIL_DZ, step)
    pads = unary_union([Point(WAREHOUSE).buffer(6.0, resolution=12), Point(OLD_HOUSE).buffer(5.0, resolution=12)])
    pads = pads.difference(out.buffer(0.3))
    if not pads.is_empty:
        m.drape("gravel", pads, PAD_DZ, step)
    if lod == 0:
        x, y = _yard_out("w436635087", 200.0)
        _clothes_line(m, x, y, 200.0)


def _yard_out(bid, ang):
    """step out of the building footprint along ang until 1 m clear of the walls."""
    poly = D.by_id[bid].poly()
    cx, cy = poly.centroid.x, poly.centroid.y
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for t in [4.0 + 0.5 * i for i in range(20)]:
        x, y = cx + ux * t, cy + uy * t
        if not poly.buffer(1.0).contains(Point(x, y)):
            return x, y
    return cx + ux * 14.0, cy + uy * 14.0


def _clothes_line(m, x0, y0, ang):
    """steel posts in a row, one wire between the end posts, two cloths hanging."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    top = float(ground(x0, y0)) + 0.06 + 2.3
    pts = [(x0 + px * t, y0 + py * t) for t in (0, 2.5, 5.0)]
    for x, y in pts:
        zz = float(ground(x, y))
        m.tube("metal_dark", [(x, y, zz), (x, y, top)], 0.03, sides=6)
    m.tube("metal_dark", [(pts[0][0], pts[0][1], top), (pts[2][0], pts[2][1], top)], 0.012, sides=4)
    for t, col in ((1.2, "#b9b3a6"), (3.4, "#9a8f7d")):
        x, y = pts[0][0] + px * t, pts[0][1] + py * t
        m.quad("fabric", (x, y, top - 0.05), (x + px * 1.1, y + py * 1.1, top - 0.05),
               (x + px * 1.1 + ux * 0.05, y + py * 1.1 + uy * 0.05, top - 0.9),
               (x + ux * 0.05, y + uy * 0.05, top - 0.9), color=col)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    # trail head where the main track leaves the wood: bench, bin, picnic table
    yield "furniture/bench", 9726.0, -6234.0, g(9726.0, -6234.0) + 0.06, 130, 1.0
    yield "furniture/bin_steel", 9728.5, -6232.5, g(9728.5, -6232.5) + 0.06, 40, 1.0
    yield "furniture/picnic_table", 9718.0, -6240.0, g(9718.0, -6240.0) + 0.06, 210, 1.0