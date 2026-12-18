"""Cell c46_07 — garage co-op fringe, sports hall, restaurant row (СПЗ Слатина).

The worn everyday layer the map data does not carry: dirt tracks through the
garage yards, a path from the boulevard crossing to the eatery row and on to
the sports hall pitch, clothes lines between the small houses north of the
boulevard, vegetable plots in their grass, and benches / bins / containers /
a few parked cars where people actually stop. Nothing in traffic lanes or
inside buildings.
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
    # track along the garage row (doors face NE), past the sheds
    ([(7412, -74), (7428, -64), (7444, -52), (7456, -44)], 1.0),
    ([(7430, -66), (7440, -78), (7448, -84)], 0.6),
    # from the uncontrolled crossing west of the eatery row, east along the shops
    ([(7466, -62), (7482, -52), (7500, -44), (7520, -40), (7545, -38)], 1.0),
    # sports hall south entrance down to the pitch
    ([(7580, -100), (7588, -110), (7594, -122)], 0.8),
    # boulevard sidewalk down to the restaurant row
    ([(7556, -148), (7562, -120), (7568, -90), (7570, -60), (7566, -46)], 0.9),
    # small houses north of the boulevard, door to door
    ([(7444, -182), (7460, -178), (7478, -174)], 0.8),
]

# clothes lines: (post_a, post_b, n_posts) — between the north house row
LINES = [
    ((7446, -180), (7454, -179), 2),
    ((7470, -172), (7478, -172), 2),
    ((7483, -175), (7488, -174), 2),
]

# vegetable plots: (centre x, centre y, rotation deg) — kept only if clear
PLOTS = [
    (7448, -174, 0), (7453, -173, 0),
    (7472, -169, 0), (7476, -168, 0),
]

# extra furniture / cars for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 7466.5, -60.5, 30, 0.95),      # crossing, on the pavement
    ("furniture/bin_steel", 7468.5, -62.0, 0, 1.0),
    ("furniture/bench", 7550.0, -44.0, 100, 0.95),     # eatery row
    ("furniture/bin_steel", 7548.0, -42.0, 0, 1.0),
    ("furniture/container", 7418.0, -88.0, 130, 1.0),  # garage co-op waste
    ("furniture/container_green", 7412.0, -92.0, 130, 1.0),
    ("furniture/container", 7446.0, -56.0, 40, 1.0),
    ("trees/shrub", 7452.0, -170.0, 0, 1.0),
    ("trees/shrub", 7461.0, -168.5, 0, 0.85),
    ("trees/fruit", 7458.0, -184.0, 0, 0.9),
    # parked cars: east side of the service road by the eatery row / sports hall
    ("vehicles/logan", 7499.5, -42.0, 182, 1.0),
    ("vehicles/punto", 7500.5, -58.0, 178, 1.0),
    ("vehicles/hatch", 7501.0, -74.0, 185, 1.0),
    ("vehicles/vaz", 7450.0, -50.0, 45, 1.0),           # by the pavement east of the garages
    ("vehicles/ducato", 7448.0, -86.0, 220, 1.0),      # by the warehouse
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
    r = rng(cell, "fringe")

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

    # ---- small fenced vegetable plots in the grass north of the boulevard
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