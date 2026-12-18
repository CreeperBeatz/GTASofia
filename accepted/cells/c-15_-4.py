"""Cell c-15_-4 — the hillside village street (Войводина могила / Полк. Стойно Бачийски).

Adds the worn everyday layer the map data does not carry: dirt footpaths worn
from every house door down to the street edge, a couple of clothes lines in the
front yards, small fenced vegetable plots on the uphill side, benches under the
roadside trees and a bin by the garage row. Nothing touches traffic lanes or
the inside of buildings; every height comes from ground(x, y).
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox

from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt over yard/grass (both sit at 0.06): 3 cm clear
PATH_W = 0.8            # half-width of the worn ribbon
FENCE_H = 0.5           # low vegetable plot fence
FENCE_T = 0.05
PLOT_W, PLOT_L = 3.2, 4.4
ROW_H = 0.45
POST_H = 1.9            # clothes-line posts
WIRE_R = 0.012
WIRE_Z = 1.72
SAG = 0.07

# clothes lines: (post a, post b, n posts) — in the front yards, checked clear at build
LINES = [
    ((-4730.0, -2342.0), (-4724.0, -2339.0), 3),
    ((-4772.0, -2366.0), (-4766.0, -2363.0), 2),
    ((-4652.0, -2372.0), (-4646.0, -2369.0), 2),
]

# vegetable plots: (centre x, centre y, rotation deg) — flat, free yard patches
PLOTS = [
    (-4736.0, -2372.0, 22),
    (-4766.0, -2324.0, 44),
    (-4622.0, -2294.0, 44),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", -4728.0, -2340.0, 105, 0.95),
    ("furniture/bin_steel", -4688.0, -2258.0, 0, 1.0),
    ("trees/shrub", -4735.0, -2358.0, 0, 1.0),
    ("trees/fruit", -4706.0, -2326.0, 0, 0.9),
    ("trees/fruit", -4631.0, -2290.0, 0, 0.85),
    ("trees/shrub", -4660.0, -2345.0, 0, 0.9),
]


def _clear_of(sf, x, y, rad=0.4):
    """True if a disc at (x, y) stays out of buildings, roads, parking and water."""
    p = Point(x, y)
    for k in ("building", "carriageway", "pavement", "parking", "water", "steps"):
        g = sf.get(k)
        if g is None or g.is_empty:
            continue
        if shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _roads(cell):
    """Residential streets of the cell as (LineString, half width)."""
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "unclassified", "tertiary"):
            continue
        pts = [p[:2] for p in r["pts"]]
        if len(pts) >= 2:
            out.append((LineString(pts), (r.get("width") or 6.0) / 2))
    return out


def _spurs(cell, sf, r):
    """Worn ribbon from each house door edge to the street edge nearest to it."""
    roads = _roads(cell)
    if not roads:
        return None
    ground_area = None
    for k in ("yard", "grass"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            ground_area = g if ground_area is None else shapely.union(ground_area, g)
    if ground_area is None:
        return None
    worn = []
    for b in [b for b in D.buildings if b.cell == cell]:
        best = None
        for e in b.edges:
            if not e.get("road") or e.get("road_dist", 99) > 35:
                continue
            i = e["i"]
            p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            for g, hw in roads:
                d = g.distance(Point(m))
                if best is None or d < best[0]:
                    t = g.project(Point(m))
                    c = g.interpolate(t)
                    n = np.array([m[0] - c.x, m[1] - c.y])
                    ln = np.hypot(*n) or 1.0
                    n = n / ln
                    best = (d, m, (c.x + n[0] * (hw - .3), c.y + n[1] * (hw - .3)))
        if best is None:
            continue
        _, m, end = best
        mid = ((m[0] + end[0]) / 2 + (r.random() - .5) * 1.2, (m[1] + end[1]) / 2 + (r.random() - .5) * 1.2)
        worn.append(LineString([m, mid, end]).buffer(PATH_W, cap_style=2, join_style=2))
    if not worn:
        return None
    return shapely.intersection(shapely.union_all(worn), ground_area)


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "village")

    worn = _spurs(cell, sf, r)
    if worn is not None and not worn.is_empty:
        # one worn layer, colour varies per patch so the ribbon is not a single tone
        for piece in (worn.geoms if worn.geom_type == "MultiPolygon" else [worn]):
            if piece.area < 3:
                continue
            mat = "soil" if r.random() < .6 else "gravel"
            tint = None if mat == "soil" else "#c4bcae"
            m.drape(mat, piece, PATH_DZ, 4 if lod == 0 else 10, tint)

    if lod:                       # lod 1: paths only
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

    # ---- small fenced vegetable plots on the uphill side of the street
    for cx, cy, rot in PLOTS:
        rect = shapely.affinity.rotate(SBox(-PLOT_W / 2, -PLOT_L / 2, PLOT_W / 2, PLOT_L / 2),
                                       rot, origin=(0, 0))
        rect = shapely.affinity.translate(rect, cx, cy)
        yard = sf.get("yard")
        if yard is None or yard.is_empty or not yard.contains(rect):
            continue
        if any(shapely.intersects(sf[k], rect) for k in ("building", "carriageway", "parking", "pavement")
               if sf.get(k) is not None and not sf[k].is_empty):
            continue
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        zs = [ground(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
              ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
               (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        ztop = max(zs) + .09
        ring = [(cx + ca * dx - sa * dy, cy + sa * dx + ca * dy) for dx, dy in
                ((-PLOT_W / 2, -PLOT_L / 2), (PLOT_W / 2, -PLOT_L / 2),
                 (PLOT_W / 2, PLOT_L / 2), (-PLOT_W / 2, PLOT_L / 2))]
        m.polygon("soil", ring, ztop, color="#8a7458")
        for i in range(4):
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


def place(cell):
    sf = surfaces(cell)
    yard = sf.get("yard"); grass = sf.get("grass")
    for name, x, y, rot, sc in PROPS:
        if not _clear_of(sf, x, y, .5):
            continue
        z = ground(x, y)
        for g in (yard, grass):
            if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
                z += 0.06
                break
        yield name, x, y, z, rot, sc
