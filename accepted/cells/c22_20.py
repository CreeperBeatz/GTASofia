"""c22_20 - Centre / Vazrazhdane west: the Centralni Hali market frontage, the
Pyrotska pedestrian lane and the Banya Bashi mosque roof silhouette.

The market hall itself is a landmark; its frontage is a car park, so the cell
only dresses the Pyrotska lane (benches, bins, two small beds). The mosque's
dome hall and minaret are mapped as plain parts (windowed blocks); we put the
lead dome, the white şerefe collar and the conical cap back on top of them.
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces

# ---- Pyrotska pedestrian lane: benches on the south side
PYR_BENCH = ((2712.0, 2429.6), (2724.0, 2427.6), (2735.0, 2428.6))
PYR_ROT = 82.0
PYR_BIN = ((2718.5, 2430.2), (2741.0, 2429.0))

# ---- mosque parts (from the map data): dome hall and minaret
MOQ_DOME = (2793.77, 2444.72, 12.3)          # x, y, part height (dome hall)
MOQ_MIN = (2775.28, 2448.15, 23.7)           # x, y, part height (minaret)
DOME_PROFILE = ((7.8, 0.0), (7.5, 1.0), (6.7, 2.8), (5.3, 4.8), (3.5, 6.4), (1.7, 7.6), (0.6, 8.3), (0.0, 8.6))
CAP_PROFILE = ((2.15, 0.0), (1.7, 1.2), (1.0, 2.6), (0.35, 3.9), (0.0, 4.4))
COLLAR_Z, COLLAR_H = 14.6, 1.2
DOME = "#8a8f94"                             # lead-grey dome
CAP = "#7d8a8c"
COLLAR = "#e6e2d6"


def _bed(m, cx, cy, L, W, ang, lod):
    """One flower bed: soil drape + low kerb ring, laid on the terrain.
    Soil at 0.15 clears both the yard patches (<=0.08) and the pavement (0.13);
    the kerb reaches 0.19, still under the 0.2 m detail band."""
    c, s = math.cos(ang), math.sin(ang)
    ring = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    m.drape("soil", shapely.Polygon(ring), dz=0.15, step=2.0)
    m.sweep("kerb", [(-0.08, 0.0), (0.08, 0.0), (0.08, 0.17), (-0.08, 0.17), (-0.08, 0.0)], ring + [ring[0]],
            z=lambda xs, ys: ground(xs, ys) + 0.02, closed=True, color="#a9a59b")
    return ring


def _dz(cell, x, y):
    """Standing height above terrain: pavement 0.13, grass/bed 0.06, parking 0."""
    sf = surfaces(cell)
    for cls, dz in (("pavement", .13), ("path_paved", .13), ("pavement_slab", .13), ("flowerbed", .06),
                    ("grass", .06), ("wood", .06), ("yard", .06), ("parking", .0), ("bare", .0)):
        g = sf.get(cls)
        if g is not None and g.contains(shapely.Point(x, y)): return dz
    return .13


def build(cell, m, lod):
    r = rng(cell, "details")
    # ---- Pyrotska: two small beds at the lane ends
    for x, y in ((2706.0, 2431.6), (2742.0, 2428.2)):
        _bed(m, x, y, 5.0, 1.6, -8.0, lod)
    # ---- Banya Bashi mosque: dome, minaret collar and cap
    b = D.by_id["w96640830"]
    dx, dy, dh = MOQ_DOME
    m.revolve("roof_metal", DOME_PROFILE, (dx, dy, b.zg + dh + 0.3), sides=16 if lod == 0 else 10, color=DOME)
    m.tube("metal_dark", [(dx, dy, b.zg + dh + 8.5), (dx, dy, b.zg + dh + 9.6)], 0.07, 6, "#5c6660")
    mx, my, mh = MOQ_MIN
    m.revolve("plaster", ((2.05, 0.0), (2.7, 0.12), (2.7, COLLAR_H - 0.15), (2.05, COLLAR_H)),
              (mx, my, b.zg + COLLAR_Z), sides=14 if lod == 0 else 8, color=COLLAR)
    m.revolve("roof_metal", CAP_PROFILE, (mx, my, b.zg + mh - 0.2), sides=14 if lod == 0 else 8, color=CAP)
    m.tube("metal_dark", [(mx, my, b.zg + mh + 4.1), (mx, my, b.zg + mh + 5.0)], 0.06, 6, "#5c6660")


def place(cell):
    for x, y in PYR_BENCH:
        yield "furniture/bench_iron", x, y, ground(x, y) + _dz(cell, x, y), PYR_ROT, 1.0
    for x, y in PYR_BIN:
        yield "furniture/bin_steel", x, y, ground(x, y) + _dz(cell, x, y), 0.0, 1.0