"""Cell c46_08 — ВТУ "Тодор Каблешков" campus: корпус 3/4 schools, two
dormitories, and the old village houses on бул. Проф. Цветан Лазаров.

Worn paths between the dorms and the school corps, through the village lane
and down to the pitch; clothes lines and small vegetable plots among the
village houses; benches, bins, bike racks and a few parked cars at the
dorm entrances. Nothing in traffic lanes or inside buildings, and nothing
near the railway level crossing at the south-west corner.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces, roads

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard/grass (they sit at 0.06): 3 cm clear
PATH_W = 1.5            # half-width of the worn ribbon
FENCE_H = 0.5           # low vegetable plot fence: crops must show over it
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.6, 5.0
ROW_H = 0.45            # crop rows inside the plots
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# the railway that crosses the boulevard at grade, SW corner: keep 9 m clear
RAIL = LineString([(7396, 64), (7440, -6)]).buffer(9)
# the four level-crossing points: keep 7 m clear of anything
CROSSINGS = [Point(x, y).buffer(7) for x, y in
             ((7403.5, 62.2), (7405.9, 57.5), (7412.5, 44.5), (7415.2, 38.4))]

# worn paths: (points, width multiplier) — draped over yard ∪ grass ∪ industrial
PATHS = [
    # dormitory 1 (7475,62) across to корпус 4 (7563,62)
    ([(7484, 64), (7500, 68), (7520, 66), (7540, 62), (7550, 60)], 1.0),
    # dormitory 2 (7528,104) up to корпус 3 (7579,140)
    ([(7538, 114), (7552, 122), (7562, 128)], 0.9),
    # the village lane: house to house along бул. Проф. Цветан Лазаров
    ([(7412, 126), (7426, 130), (7438, 140), (7444, 156), (7440, 174)], 0.9),
    # village out to the campus yard
    ([(7448, 150), (7468, 148), (7490, 144), (7510, 142), (7520, 142)], 0.8),
    # from the service road down to the pitch (7585,11)
    ([(7550, 22), (7565, 16), (7578, 12)], 0.7),
    # south of dormitory 2, along the yard
    ([(7520, 96), (7530, 92), (7540, 90)], 0.7),
]

# clothes lines: (post_a, post_b, n_posts) — between the village houses
LINES = [
    ((7424, 125), (7429, 125), 2),
    ((7414, 182), (7422, 183), 2),
    ((7424, 188), (7430, 189), 2),
    ((7437, 132), (7443, 133), 2),
]

# vegetable plots: (centre x, centre y, rotation deg) — kept only if clear
PLOTS = [
    (7420, 172, 0), (7424, 170, 0), (7435, 170, 0),
    (7424, 116, 0),
]

# extra furniture / cars for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 7531.0, 170.0, 200, 0.95),       # on the footway by корпус 3
    ("furniture/bench", 7518.0, 142.0, 90, 0.95),        # campus yard
    ("furniture/bin_steel", 7485.0, 52.0, 0, 1.0),       # dorm 1 entrance
    ("furniture/bin_steel", 7496.0, 100.0, 0, 1.0),      # dorm 2 entrance
    ("furniture/bike_rack", 7560.0, 128.0, 90, 1.0),     # корпус 3
    ("furniture/container", 7495.0, 70.0, 0, 1.0),       # dorm 1 waste, in the gap between the slabs
    ("furniture/container_green", 7556.0, 104.0, 90, 1.0),
    ("trees/shrub", 7420.0, 128.0, 0, 1.0),
    ("trees/shrub", 7440.0, 133.0, 0, 0.85),
    ("trees/fruit", 7448.0, 152.0, 0, 0.9),
    # parked cars: west side of the service road (7544,69)-(7547,50)-(7542,28)
    ("vehicles/compact", 7540.0, 62.0, 270, 1.0),
    ("vehicles/saloon", 7542.0, 52.0, 270, 1.0),
    ("vehicles/logan", 7541.0, 72.0, 270, 1.0),
]


def _bld(cell):
    """Union of the real building footprints (the 'building' surface can lag)."""
    geoms = [b.poly() for b in D.buildings if b.cell == cell]
    return shapely.union_all(geoms) if geoms else shapely.GeometryCollection()


def _clear_of(sf, bld, x, y, rad=0.4, kinds=("carriageway", "pavement", "parking", "water", "steps")):
    """True if a disc at (x, y) stays out of buildings, roads and parking."""
    p = Point(x, y)
    if not bld.is_empty and shapely.intersects(bld, p.buffer(rad)):
        return False
    for k in kinds:
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _ground_kind(sf, x, y):
    for k in ("pavement", "path_paved", "yard", "grass", "path_unpaved"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return k
    return None


def _rail_free(x, y, rad=0.0):
    """True away from the railway and the level crossing."""
    p = Point(x, y).buffer(rad) if rad else Point(x, y)
    if shapely.intersects(RAIL, p):
        return False
    return not any(shapely.intersects(c, p) for c in CROSSINGS)


def build(cell, m, lod):
    sf = surfaces(cell)
    bld = _bld(cell)
    ground_shapes = shapely.union_all(
        [sf[k] for k in ("yard", "industrial", "grass")
         if sf.get(k) is not None and not sf[k].is_empty])
    if not bld.is_empty:
        ground_shapes = ground_shapes.difference(bld)
    if ground_shapes.is_empty:
        return
    r = rng(cell, "campus")

    # ---- worn dirt paths, draped 3 cm over the yard / grass
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=1, join_style=1)   # round: worn edges, not kerbs
        worn = line.intersection(ground_shapes).difference(RAIL)
        for c in CROSSINGS:
            worn = worn.difference(c)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < .5 else "soil"
        tint = None if r.random() < .5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb), n in LINES:
        if not all(_clear_of(sf, bld, x, y, .3) and _rail_free(x, y, .3) for x, y in ((xa, ya), (xb, yb))):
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

    # ---- small fenced vegetable plots among the village houses
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2),
                                       rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        if not ground_shapes.contains(rect):
            continue
        if not bld.is_empty and shapely.intersects(bld, rect):
            continue
        if any(shapely.intersects(sf[k], rect) for k in ("carriageway", "parking", "pavement")
               if sf.get(k) is not None and not sf[k].is_empty):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        zs = [ground(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
              ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
               (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        ztop = max(zs) + .09          # soil 3 cm over the drape, never coplanar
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
            tint = (None, "#e8ecd8", "#f2f0dc")[int(r.random() * 3)]
            m.box("grass", ((x0 + x1) / 2, (y0 + y1) / 2, ztop + ROW_H / 2 + .01), (L, .4 + .1 * r.random(), ROW_H),
                  rot=ang, color=tint, bottom=False)


def place(cell):
    sf = surfaces(cell)
    bld = _bld(cell)
    for name, x, y, rot, sc in PROPS:
        if not _rail_free(x, y, 1.6):
            continue
        if name.startswith("vehicles/"):
            if not _clear_of(sf, bld, x, y, 1.6, kinds=()):   # cars may touch the road edge
                continue
            if roads.in_lane(x, y, .25):
                q = roads.push_out(x, y, .55)
                if q is None or math.dist(q, (x, y)) > 4:
                    continue
                x, y = q
            k = _ground_kind(sf, x, y)
            z = ground(x, y) + (.13 if k in ("pavement", "path_paved") else 0)
            yield name, x, y, z, rot, sc
            continue
        if not _clear_of(sf, bld, x, y, .5, kinds=("carriageway", "parking", "water", "steps")):
            continue   # furniture may stand on the pavement
        k = _ground_kind(sf, x, y)
        z = ground(x, y)
        if k in ("pavement", "path_paved"):
            z += 0.13
        elif k in ("yard", "grass"):
            z += 0.06
        yield name, x, y, z, rot, sc