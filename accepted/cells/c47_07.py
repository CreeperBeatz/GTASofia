"""Cell c47_07 — the giant warehouse, car wash, house and the village edge
by the boulevard (СПЗ Слатина).

Worn tracks around the warehouse and between the sheds, a path from the
gate by the boulevard into the yard, clothes lines and small vegetable plots
in the village strip, bins / containers / benches and a few parked cars.
Nothing in traffic lanes or inside buildings.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces, roads

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard/industrial (they sit at 0.06): 3 cm clear
PATH_W = 1.5            # half-width of the worn ribbon
FENCE_H = 0.5           # low vegetable plot fence: crops must show over it
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.6, 5.0
ROW_H = 0.45            # crop rows inside the plots
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# worn paths: (points, width multiplier) — draped over yard ∪ industrial ∪ grass
PATHS = [
    # from the gate by the boulevard into the yard and on to the unclassified street
    ([(7618, -174), (7626, -170), (7634, -167), (7641, -164)], 1.0),
    # car wash to the house beside it
    ([(7705, -127), (7704, -130)], 0.7),
    # track around the east and south of the giant warehouse
    ([(7790, -136), (7796, -118), (7798, -100)], 0.9),
    ([(7756, -134), (7768, -140), (7780, -146)], 0.8),
    # village lane by the small houses at the north end
    ([(7648, -38), (7647, -26), (7646, -16)], 0.8),
    ([(7790, -30), (7789, -16)], 0.7),
    # strip south of the boulevard
    ([(7684, -183), (7692, -185)], 0.7),
]

# clothes lines: (post_a, post_b, n_posts)
LINES = [
    ((7646, -20), (7652, -19), 2),
    ((7788, -24), (7794, -23), 2),
    ((7626, -168), (7632, -167), 2),
]

# vegetable plots: (centre x, centre y, rotation deg) — kept only if clear
PLOTS = [
    (7644, -22, 0), (7648, -14, 0),
    (7630, -168, 0),
]

# extra furniture / cars for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bin_steel", 7696.0, -124.0, 0, 1.0),    # car wash
    ("furniture/bin_steel", 7695.0, -131.0, 0, 1.0),    # house
    ("furniture/bench", 7620.0, -170.0, 60, 0.95),       # by the gate
    ("furniture/container", 7756.0, -130.0, 90, 1.0),    # warehouse waste
    ("furniture/container", 7764.0, -138.0, 90, 1.0),
    ("furniture/container_green", 7752.0, -126.0, 90, 1.0),
    ("trees/shrub", 7650.0, -25.0, 0, 1.0),
    ("trees/shrub", 7786.0, -26.0, 0, 0.85),
    ("trees/fruit", 7641.0, -34.0, 0, 0.9),
    # parked cars along the service road past the car wash / warehouse
    ("vehicles/hatch", 7692.0, -105.0, 348, 1.0),
    ("vehicles/compact", 7716.0, -112.0, 345, 1.0),
    ("vehicles/saloon", 7771.0, -144.0, 20, 1.0),
    ("vehicles/wagon", 7778.0, -147.0, 25, 1.0),
    ("vehicles/logan", 7650.0, -37.0, 90, 1.0),          # village lane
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
    r = rng(cell, "warehouse")

    # ---- worn dirt tracks, draped 3 cm over the yard / industrial ground
    for pts, wm in PATHS:
        line = LineString(pts).buffer(PATH_W * wm, cap_style=1, join_style=1)   # round: worn edges, not kerbs
        worn = line.intersection(ground_shapes)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < .5 else "soil"
        tint = None if r.random() < .5 else ("#c9c2b4" if mat == "gravel" else "#b7a894")
        m.drape(mat, worn, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only, nothing else
        return

    # ---- clothes lines: wooden posts + sagging wire
    for (xa, ya), (xb, yb), n in LINES:
        if not all(_clear_of(sf, bld, x, y, .3) for x, y in ((xa, ya), (xb, yb))):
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

    # ---- small fenced vegetable plots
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