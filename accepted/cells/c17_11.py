"""c17_11 - the hospital's technical south yard: diagnostics wing, waste
incinerator, service sheds, and the old doctor's villa in its fenced garden.

The villa yard is fenced with no gate in the data, so nothing of mine goes
inside it; the details stay on the public side:
  - a worn footpath from the south road up the grass to the ward wing
  - two flower beds with a low concrete curb (one on the villa-lawn strip,
    one by the ward path)
  - three benches (one looking across the road at the villa) and three bins
Nothing stands in a traffic lane or inside a building; every height comes
from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes in metres ----
WORN_DZ = 0.08          # worn path over grass
CURB_H = 0.30           # flower-bed curb height
CURB_W = 0.16           # flower-bed curb width

# paths: [(points, width, material, dz)]
PATHS = [
    # south road -> up the grass to the ward wing
    ([(1730, 769), (1733, 781), (1736, 793)], 1.5, "grass_dry", WORN_DZ),
]

# flower beds: [(x0, y0, x1, y1)] - curb + soil, shrubs planted by place()
BEDS = [(1679, 752, 1685, 757), (1737, 780, 1744, 785)]

# benches: (x, y, rot_deg) - rot 0 faces +x
BENCHES = [
    (1688, 754, 270),   # villa lawn, looking across the road at the villa
    (1677, 752, 180),   # by the service shed
    (1728, 772, 0),     # ward path, looking at the path
]
BINS = [(1691, 757), (1677, 756), (1726, 776)]
SHRUBS_PER_BED = 4


def build(cell, m, lod):
    for pts, w, mat, dz in PATHS:
        m.ribbon(mat, pts, w, lambda xs, ys, dz=dz: ground(xs, ys) + dz,
                 color="#e6ddc8" if mat == "grass_dry" else None)

    if lod < 1:
        for x0, y0, x1, y1 in BEDS:
            ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            m.sweep("kerb", [(-CURB_W / 2, 0.0), (-CURB_W / 2, CURB_H), (CURB_W / 2, CURB_H), (CURB_W / 2, 0.0)],
                    ring, z=lambda xs, ys: ground(xs, ys) + 0.02, closed=True, color="#b5b1a8")
            m.drape("soil", shapely.Polygon([(x0 + .2, y0 + .2), (x1 - .2, y0 + .2), (x1 - .2, y1 - .2), (x0 + .2, y1 - .2)]),
                    0.10, 1.0, color="#c9c2b2")


def place(cell):
    for x, y, rot in BENCHES:
        q = R.push_out(x, y, 0.6)
        if q:
            yield "furniture/bench", q[0], q[1], ground(*q), rot, 1.0
    for x, y in BINS:
        q = R.push_out(x, y, 0.6)
        if q:
            yield "furniture/bin_steel", q[0], q[1], ground(*q), rng(x, y, "bin").uniform(0, 360), 1.0
    r = rng(cell, "beds")
    for x0, y0, x1, y1 in BEDS:
        for i in range(SHRUBS_PER_BED):
            x = x0 + 0.8 + (x1 - x0 - 1.6) * (i + r.uniform(-.2, .2)) / max(1, SHRUBS_PER_BED - 1)
            y = y0 + 0.7 + (y1 - y0 - 1.4) * r.uniform(0.2, 0.8)
            yield "trees/shrub", x, y, ground(x, y) + 0.10, r.uniform(0, 360), r.uniform(0.42, 0.58)