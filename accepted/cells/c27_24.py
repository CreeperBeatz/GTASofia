"""c27_24 - Oborishte north-west: the old polyclinic quarter.

The hospital campus sits at the south-west on its own drive off the southern street;
a brick 4-storey staff block stands behind it. A wide railway / scrub corridor cuts
diagonally across the cell (left alone). North-east is a small industrial yard with
shops, the 12-storeglass office and a fenced substation. Two old houses with little
gardens sit at the south edge by the canal head.

What this file adds (the generic modules leave it empty):
  - worn soil footpaths people actually take: off the drive corner to the hospital
    doors, along the campus, and from Индустриална to the shop doors;
  - a clothes line and a firewood stack in the south houses' gardens;
  - benches, bins, an info board and bike racks by the hospital entrance (place()).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL = "#a9c0d6"          # cool tint: keeps the soil texture dusty grey, not orange
GRAVEL = "#d4d2cc"
STEP = 4.0


def _free(cell):
    """surfaces that a worn path may run over: everything unpaved and not a road."""
    sf = surfaces(cell)
    keep = [sf[k] for k in ("yard", "grass", "industrial", "bare", "wood") if sf.get(k) is not None]
    return unary_union(keep) if keep else None


def _path(m, pts, w, free, dz=0.11):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(free)
    if g.is_empty: return
    m.drape("soil", g, dz, STEP, SOIL)


def build(cell, m, lod):
    if lod > 0: return
    x0, y0, x1, y1 = cell_box(cell).bounds
    cellg = sbox(x0, y0, x1, y1)
    free = _free(cell)
    if free is None: return
    free = free.intersection(cellg)

    # ---- hospital campus: the footpath off the drive corner, round the drop-off lane
    _path(m, [(3651, 3208), (3657, 3213), (3662, 3217)], 1.8, free)
    _path(m, [(3664, 3218), (3670, 3221), (3677, 3224), (3685, 3228), (3692, 3232)], 1.8, free)  # past the doors, east of the lane
    _path(m, [(3640, 3212), (3652, 3210)], 1.4, free)                        # from the south pavement across
    # ---- north-east shops: from Индустриална to the shop door and round the corner
    _path(m, [(3762, 3338), (3766, 3344), (3770, 3350)], 1.8, free)
    _path(m, [(3770, 3350), (3782, 3352), (3792, 3350)], 1.5, free)
    # ---- a short cut through the industrial yard towards the tower entry
    _path(m, [(3748, 3344), (3748, 3352)], 1.6, free)

    # ---- south houses: clothes line, firewood stack
    r = rng(cell, "garden")
    for (px, py), (qx, qy) in ((( 3734.5, 3203.0), (3740.5, 3204.2)), ((3744.0, 3219.5), (3749.0, 3218.2))):
        if R.in_lane(px, py) or R.in_lane(qx, qy): continue
        z0, z1 = ground(px, py), ground(qx, qy)
        m.tube("metal", [(px, py, z0), (px, py, z0 + 2.1)], 0.03, 5)
        m.tube("metal", [(qx, qy, z1), (qx, qy, z1 + 2.1)], 0.03, 5)
        m.tube("metal_dark", [(px, py, z0 + 2.05), (qx, qy, z1 + 2.05)], 0.008, 4)
        # a couple of things on the line
        for t in (0.3, 0.62):
            x = px + (qx - px) * t; y = py + (qy - py) * t; z = z0 + (z1 - z0) * t + 2.0
            c = r.choice(("#b9b4a4", "#8f9aa6", "#a6786a", "#c9c2b0"))
            m.quad("fabric", (x - .28, y, z), (x + .28, y, z), (x + .26, y, z - .62), (x - .26, y, z - .62), color=c)
    # firewood stack under the window of the first house
    fx, fy = 3718.6, 3204.6
    if not R.in_lane(fx, fy):
        z = ground(fx, fy)
        m.box("wood", (fx, fy, z + .14), (.75, .5, .28), rot=20, color="#7d6248")
        m.box("wood", (fx + .1, fy + .12, z + .39), (.6, .4, .22), rot=65, color="#8a6d50")


def place(cell):
    sf = surfaces(cell)
    built = unary_union([g for g in sf.get("building", []).geoms] if hasattr(sf.get("building"), "geoms") else [sf["building"]]) if sf.get("building") is not None else None

    def ok(x, y, kinds=("yard", "grass", "pavement", "path_paved", "industrial")):
        if built is not None and shapely.covers(built, Point(x, y)): return False
        if R.in_lane(x, y, .4): return False
        p = Point(x, y)
        return any(sf.get(k) is not None and shapely.covers(sf[k], p) for k in kinds)

    def z(x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway"):
            if sf.get(k) is not None and shapely.covers(sf[k], p): return ground(x, y) + .13
        return ground(x, y) + .06

    out = []
    # ---- hospital entrance: benches on the grass strip beside the drop-off lane,
    #      all facing back towards the doors at (3666.6, 3229.6)
    ex, ey = 3666.6, 3229.6
    for (x, y) in ((3675.5, 3223.0), (3683.0, 3228.5)):
        rot = math.degrees(math.atan2(ey - y, ex - x))
        if ok(x, y): out.append(("furniture/bench_iron", x, y, z(x, y), rot + rng(x, y, "br").uniform(-5, 5), 1.0))
    for (x, y) in ((3672.5, 3221.5), (3680.5, 3227.0)):
        if ok(x, y): out.append(("furniture/bin_steel", x, y, z(x, y), rng(x, y, "bn").uniform(0, 360), 1.0))
    if ok(3670.5, 3219.5, kinds=("pavement", "yard", "grass")): out.append(("furniture/info_board", 3670.5, 3219.5, z(3670.5, 3219.5), 130, 1.0))
    if ok(3686.5, 3230.5): out.append(("furniture/bike_rack", 3686.5, 3230.5, z(3686.5, 3230.5), 118, 1.0))
    # ---- N-E shops: a group of waste containers at the back, one bin at the door
    for i, (x, y, a) in enumerate(((3786.5, 3358.0, 128), (3788.2, 3359.4, 128))):
        if ok(x, y, kinds=("industrial", "yard")): out.append(("furniture/container" if i else "furniture/container_green", x, y, z(x, y), a, 1.0))
    if ok(3766.5, 3341.5): out.append(("furniture/bin_steel", 3766.5, 3341.5, z(3766.5, 3341.5), 30, 1.0))
    # ---- south houses: a few shrubs in the gardens
    for (x, y) in ((3722.5, 3203.0), (3735.5, 3200.5), (3746.0, 3216.0), (3752.5, 3229.5)):
        if ok(x, y, kinds=("grass", "yard")): out.append(("trees/shrub", x, y, z(x, y), rng(x, y, "sh").uniform(0, 360), rng(x, y, "sh2").uniform(.8, 1.3)))
    yield from out