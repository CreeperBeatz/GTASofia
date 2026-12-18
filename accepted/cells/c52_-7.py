"""c52_-7 — 7-ми 11-ти километър: the office centre, the customers' lot and the
bare construction plot on the west shoulder of the hill.

What this file adds: the mesh hoarding fence around the open construction plot
(posts, rails and see-through panels, as every Sofia site is fenced), the little
guard booth and bollards at the entrance of the private parking, worn paths from
the customers' lot to the shop and to the office door, and the shrubs / benches /
bins / racks the lots and the wood edge collect.

build(cell, m, lod): lod 0 full (fence, booth, paths), lod 1 booth + paths, lod 2 nothing.
place(cell): shrubs, benches, bins, bike racks, cabinets, notice board.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box

CELL = "c52_-7"

PATH_DZ = 0.09
FENCE_H = 2.0           # mesh hoarding height
BAY = 2.6               # post spacing
# the plot (landuse=construction w1033009206) is fenced where it is open to the
# public and inside this cell: south edge to the scrub, east edge to the wood;
# the west part of the plot (with the Sport Depot on it) belongs to c51_-7 and
# the north edge is taken by the customers' parking, so neither gets a fence
FENCE = [[(8600.0, -2901.6), (8658.3, -2901.6)],
         [(8658.4, -2901.6), (8658.4, -2832.4)]]
BOOTH = (8726.5, -2962.5)        # guard booth north of the office centre's wall,
                                 # beside the drive into the private parking
BOLLARDS = [(8719.8, -2963.5), (8724.8, -2961.5)]
PATHS = [[(8650, -2856), (8636, -2850), (8622, -2846)],          # customers' lot -> shop
         [(8682, -2952), (8690, -2948), (8700, -2944)],           # road crossing -> private lot
         [(8695, -3000), (8701, -3000.5), (8704, -3000.8)]]       # lot edge -> office door
SHRUBS = [(8600, -2850), (8603, -2846), (8596, -2845), (8620, -2792), (8624, -2796),
          (8600, -2905), (8606, -2908), (8612, -2906), (8686, -2995), (8684, -2988),
          (8664, -2870), (8667, -2864), (8640, -2852), (8632, -2856), (8646, -2846)]
BENCHES = [(8704, -3003, 53), (8649, -2856, 180)]
BINS = [(8650, -2858), (8686, -2934), (8731.5, -2968)]
RACKS = [(8646, -2860, 10), (8714.5, -2948.5, 80)]
CABINETS = [(8731, -2958), (8662, -2880)]
DZ = {"pavement": 0.13, "path_paved": 0.13, "path_unpaved": 0.02, "cycleway": 0.13,
      "grass": 0.06, "wood": 0.06, "yard": 0.06, "playground": 0.06, "parking": 0.0,
      "bare": 0.0, "industrial": 0.0}


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "path_unpaved", "parking", "carriageway", "building"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and shapely.covers(g, p): return k
    return None


def _fence(m, x0, y0, x1, y1, r):
    """One run of mesh hoarding: galvanized posts, two rails, see-through panel."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    n = max(1, round(L / BAY))
    for i in range(n + 1):
        t = i / n
        x, y = x0 + dx * t, y0 + dy * t
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.1), (x, y, z + FENCE_H)], 0.045, 4, "#7d8286")
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        xa, ya = x0 + dx * t0, y0 + dy * t0
        xb, yb = x0 + dx * t1, y0 + dy * t1
        za, zb = float(ground(xa, ya)), float(ground(xb, yb))
        for h, rad in ((FENCE_H - 0.05, 0.02), (1.0, 0.015)):
            m.tube("metal", [(xa, ya, za + h), (xb, yb, zb + h)], rad, 4, "#868c88")
        col = "#7e877c"                       # dusty green-grey hoarding sheet
        for s in (0.0, 0.016):                       # panel seen from both sides
            m.quad("metal", (xa - uy * s, ya + ux * s, za + 0.15), (xb - uy * s, yb + ux * s, zb + 0.15),
                   (xb - uy * s, yb + ux * s, zb + FENCE_H - 0.05), (xa - uy * s, ya + ux * s, za + FENCE_H - 0.05), col)


def build(cell, m, lod):
    if cell != CELL or lod > 1: return
    bx = cell_box(cell)
    sf = surfaces(cell)
    r = rng(cell, "desire")

    if lod == 0:
        # ---- mesh hoarding around the construction plot
        for (x0, y0), (x1, y1) in FENCE:
            _fence(m, x0, y0, x1, y1, r)

        # ---- guard booth at the private parking entrance
        bx0, by0 = BOOTH
        z = float(ground(bx0, by0))
        m.box("concrete", (bx0, by0, z + 0.12), (1.9, 1.7, 0.24), color="#a9a59b")
        m.box("plaster", (bx0, by0, z + 1.35), (1.7, 1.5, 2.5), color="#c7c2b6")
        m.quad("glass", (bx0 - 0.86, by0 - 0.62, z + 2.2), (bx0 - 0.86, by0 + 0.62, z + 2.2),
               (bx0 - 0.86, by0 + 0.62, z + 1.5), (bx0 - 0.86, by0 - 0.62, z + 1.5), "#7d94a0")
        m.box("flat", (bx0, by0, z + 2.68), (2.1, 1.9, 0.16), color="#8f8a80")

    # ---- worn paths
    step = 2.0 if lod == 0 else 8.0
    off = sf.get("carriageway")
    for line in PATHS:
        pts = [(x + r.uniform(-1.0, 1.0), y + r.uniform(-1.0, 1.0)) for (x, y) in line]
        g = LineString(pts).buffer(r.uniform(0.7, 1.0), cap_style=1).intersection(bx)
        if off is not None: g = g.difference(off)
        if g.is_empty or g.area < 3: continue
        m.drape("soil", g, PATH_DZ, step, "#8a7a63" if r.random() < 0.3 else None)


def place(cell):
    """shrub islands in the lots, benches, bins, racks, cabinets, notice board"""
    if cell != CELL: return
    sf = surfaces(cell)
    r = rng(cell, "props")

    def z_at(x, y):
        return float(ground(x, y)) + DZ.get(_cls(sf, x, y) or "", 0.06) - 0.04

    def ok(x, y, skip=("building", "carriageway", None)):
        return _cls(sf, x, y) not in skip

    # ---- shrubs: islands of the customers' lot, south of the fence, wood edges
    for (x, y) in SHRUBS:
        if not ok(x, y, ("building", "carriageway", None)): continue
        nm = "trees/shrub" if r.random() < 0.6 else "trees/shrub_b"
        yield nm, x, y, z_at(x, y), r.uniform(0, 360), r.uniform(0.9, 1.25)

    # ---- bollards closing the drive between booth and fence line
    for (x, y) in BOLLARDS:
        if not ok(x, y, ("building", "carriageway", None)): continue
        yield "furniture/bollard", x, y, z_at(x, y), 0.0, 1.0

    # ---- benches: one for the office door, one at the shop side of the lot
    for (x, y, rot) in BENCHES:
        if not ok(x, y, ("building", "carriageway", None)): continue
        nm = "furniture/bench_iron" if r.random() < 0.5 else "furniture/bench"
        yield nm, x, y, z_at(x, y), rot + r.uniform(-6, 6), 0.94 + 0.1 * r.random()

    # ---- bins at the lot corners and by the booth
    for (x, y) in BINS:
        if not ok(x, y, ("building", "carriageway", None)): continue
        yield "furniture/bin_steel", x, y, z_at(x, y), r.uniform(0, 360), 1.0

    # ---- bike racks
    for (x, y, rot) in RACKS:
        if not ok(x, y, ("building", "carriageway", None)): continue
        yield "furniture/bike_rack", x, y, z_at(x, y), rot, 1.0

    # ---- green transformer cabinets
    for (x, y) in CABINETS:
        if not ok(x, y, ("building", "carriageway", None)): continue
        yield "furniture/cabinet_s", x, y, z_at(x, y), r.uniform(0, 360), 1.0

    # ---- notice board on the hoarding, facing the road side of the plot
    if ok(8660.5, -2840, ("building", "carriageway", None)):
        yield "furniture/info_board", 8660.5, -2840, z_at(8660.5, -2840), 270.0, 1.0