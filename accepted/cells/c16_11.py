"""c16_11 - the hospital's inner courtyard between the main wing, the
administration and the allergy clinic.

The generic modules leave the courtyard empty. What is added here:
  - two small paved paths: a spine from the old paved strip north to the
    wall of the children's clinic, and a branch west to the administration
    door
  - three flower beds with a low concrete curb (two in the courtyard, one
    by the south road)
  - three benches (one on the old strip by the garage road), three bins
Nothing stands in a traffic lane or inside a building; every height comes
from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes in metres ----
PAVE_DZ = 0.13          # paved surfaces above terrain
CURB_H = 0.30           # flower-bed curb height
CURB_W = 0.16           # flower-bed curb width

# paved paths: [(points, width)]
PATHS = [
    # spine: old strip -> children's clinic south wall
    ([(1550, 693), (1550, 698), (1550, 701.5)], 2.0),
    # branch: spine -> administration south-west corner
    ([(1550, 697), (1558, 698), (1565, 699)], 1.8),
]

# flower beds: [(x0, y0, x1, y1)] - curb + soil, shrubs planted by place()
BEDS = [(1553, 700.3, 1562, 701.9), (1543, 694, 1547.5, 700), (1587, 765.5, 1594, 770.5)]

# benches: (x, y, rot_deg) - rot 0 faces +x
BENCHES = [
    (1552.5, 694.5, 180),  # courtyard, looking at the spine
    (1558, 694.5, 90),     # courtyard, looking at the administration branch
    (1531, 687.5, 0),      # on the old strip, by the garage road
]
BINS = [(1552.3, 700.8), (1566, 695.5), (1533, 690)]
SHRUBS_PER_BED = 4


def build(cell, m, lod):
    for pts, w in PATHS:
        m.ribbon("paving_slab", pts, w, lambda xs, ys: ground(xs, ys) + PAVE_DZ)

    if lod < 1:
        for x0, y0, x1, y1 in BEDS:
            ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            m.sweep("kerb", [(-CURB_W / 2, 0.0), (-CURB_W / 2, CURB_H), (CURB_W / 2, CURB_H), (CURB_W / 2, 0.0)],
                    ring, z=lambda xs, ys: ground(xs, ys) + 0.02, closed=True, color="#b5b1a8")
            m.drape("soil", shapely.Polygon([(x0 + .2, y0 + .2), (x1 - .2, y0 + .2), (x1 - .2, y1 - .2), (x0 + .2, y1 - .2)]),
                    0.10, 1.0, color="#c9c2b2")


def place(cell):
    sf = surfaces(cell)
    paved = [sf[k] for k in ("path_paved", "pavement") if sf.get(k) is not None]
    paved = shapely.union_all(paved) if paved else shapely.Polygon()
    shapely.prepare(paved)

    def z(x, y):
        return ground(x, y) + (PAVE_DZ if paved.contains(Point(x, y)) else 0.0)

    for x, y, rot in BENCHES:
        q = R.push_out(x, y, 0.6)
        if q:
            yield "furniture/bench", q[0], q[1], z(*q), rot, 1.0
    for x, y in BINS:
        q = R.push_out(x, y, 0.6)
        if q:
            yield "furniture/bin_steel", q[0], q[1], z(*q), rng(x, y, "bin").uniform(0, 360), 1.0
    r = rng(cell, "beds")
    for x0, y0, x1, y1 in BEDS:
        for i in range(SHRUBS_PER_BED):
            x = x0 + 0.8 + (x1 - x0 - 1.6) * (i + r.uniform(-.2, .2)) / max(1, SHRUBS_PER_BED - 1)
            y = y0 + 0.7 + (y1 - y0 - 1.4) * r.uniform(0.2, 0.8)
            yield "trees/shrub", x, y, ground(x, y) + 0.10, r.uniform(0, 360), r.uniform(0.42, 0.58)
