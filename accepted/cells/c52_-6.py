"""c52_-6 — 7-ми 11-ти километър: the wooded slope between the gravel lot and Обиколна.

The hillside is mostly wood and the two blocks (бл. 642 and the small brick one)
stand at its foot along the road; this file adds what grows there: worn dirt
paths cut diagonally across the wood from the lot and the service road, shrub
thickets softening the hard edges of the gravel lot and the blank plinth of
бл. 642, and the few benches / bins / notice board a walked slope collects.

build(cell, m, lod): lod 0 full (paths), lod 1 the paths coarser, lod 2 nothing.
place(cell): shrub thickets, benches, bins, bike rack, cabinet, notice board.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box

CELL = "c52_-6"

PATH_DZ = 0.09          # worn dirt: above the grass drape (0.06), no z-fighting
PATH_W = (0.8, 1.1)     # half width of the worn strip
# worn paths across the hillside: (parking -> бл.642 south-west corner),
# (service-road gate -> lot), (lot -> up the wood to the brick block),
# (service road -> grass flat to the south)
PATHS = [[(8660, -2676), (8688, -2678), (8712, -2676), (8736, -2672)],
         [(8651, -2765), (8642, -2752), (8636, -2738)],
         [(8698, -2678), (8702, -2660), (8712, -2646), (8730, -2636), (8747, -2633)],
         [(8636, -2738), (8650, -2744), (8668, -2748)]]
# shrub thickets: (x, y) clusters along the hard edges of the lot and the wood
THICKETS = [(8657.5, -2682), (8659, -2676), (8657, -2670), (8659.5, -2664), (8656.5, -2660),
            (8746, -2690.5), (8749, -2691), (8752.5, -2690.5), (8755.5, -2689.5), (8743.5, -2688.5),
            (8664, -2660), (8666, -2656), (8604, -2766), (8608, -2762), (8601, -2760),
            (8710, -2643), (8714, -2649), (8696, -2652), (8700, -2647)]
BENCHES = [(8663.5, -2674, 90), (8712, -2646.5, 90), (8735, -2636, 90)]
BINS = [(8665.5, -2672), (8654, -2764), (8770, -2612)]
CABINETS = [(8735.5, -2641), (8698.5, -2756)]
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


def build(cell, m, lod):
    if cell != CELL or lod > 1: return
    bx = cell_box(cell)
    sf = surfaces(cell)
    step = 1.5 if lod == 0 else 8.0
    r = rng(cell, "desire")

    off = sf.get("carriageway")
    for line in PATHS:
        pts = [(x + r.uniform(-0.7, 0.7), y + r.uniform(-0.7, 0.7)) for (x, y) in line]
        g = LineString(pts).buffer(r.uniform(1.0, 1.35), cap_style=1, join_style=1).intersection(bx)
        if off is not None: g = g.difference(off)
        if g.is_empty or g.area < 3: continue
        m.drape("soil", g, PATH_DZ, step, "#8a7a63" if r.random() < 0.3 else None)
        if lod: continue
        # soil speckles spilling over the strip's edge: breaks the flat-ribbon look
        ls = LineString(pts)
        for _ in range(max(6, int(ls.length / 5))):
            px, py = ls.interpolate(r.random()).coords[0]
            blob = Point(px + r.uniform(-0.9, 0.9), py + r.uniform(-0.9, 0.9)) \
                .buffer(r.uniform(0.45, 1.2), resolution=5).intersection(bx)
            if off is not None: blob = blob.difference(off)
            if blob.is_empty or blob.area < 0.3: continue
            m.drape("soil", blob, PATH_DZ + 0.03, step, r.choice(("#7c6d55", "#95866d", "#6f6250")))


def place(cell):
    """shrub thickets, benches on the walked paths, bins, bike rack, cabinets"""
    if cell != CELL: return
    sf = surfaces(cell)
    r = rng(cell, "props")

    def z_at(x, y):
        return float(ground(x, y)) + DZ.get(_cls(sf, x, y) or "", 0.06) - 0.04

    def ok(x, y, skip=("building", "carriageway", None)):
        return _cls(sf, x, y) not in skip

    # ---- shrub thickets along the lot edge, the plinth of бл. 642 and the wood
    for (x, y) in THICKETS:
        if not ok(x, y, ("building", "carriageway", "parking", None)): continue
        nm = "trees/shrub" if r.random() < 0.6 else "trees/shrub_b"
        yield nm, x, y, z_at(x, y), r.uniform(0, 360), r.uniform(0.95, 1.3)

    # ---- benches: long axis across the slope (the hill falls away to the east)
    for (x, y, rot) in BENCHES:
        if not ok(x, y, ("building", "carriageway", "parking", None)): continue
        nm = "furniture/bench_iron" if r.random() < 0.5 else "furniture/bench"
        yield nm, x, y, z_at(x, y), rot + r.uniform(-5, 5), 0.94 + 0.1 * r.random()

    # ---- bins at the lot gate and where the path meets the wood
    for (x, y) in BINS:
        if not ok(x, y, ("building", "carriageway", None)): continue
        yield "furniture/bin_steel", x, y, z_at(x, y), r.uniform(0, 360), 1.0

    # ---- bike rack by the second lift gate of the service road
    if ok(8615.5, -2704, ("building", "carriageway", None)):
        yield "furniture/bike_rack", 8615.5, -2704, z_at(8615.5, -2704), 20.0, 1.0

    # ---- notice board at the head of the wood path (where people enter the wood)
    if ok(8664.5, -2664, ("building", "carriageway", "parking", None)):
        yield "furniture/info_board", 8664.5, -2664, z_at(8664.5, -2664), 250.0, 1.0

    # ---- green transformer cabinets on the slope
    for (x, y) in CABINETS:
        if not ok(x, y, ("building", "carriageway", None)): continue
        yield "furniture/cabinet_s", x, y, z_at(x, y), r.uniform(0, 360), 1.0