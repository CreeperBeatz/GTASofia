"""c33_-10: the National Sports Academy campus (НСА "Васил Левски"): the big U-shaped
university building with two inner courtyards, the athletics field to the west and a
parking lot. Added here: worn gravel paths through the courtyards and across the grass,
paved entrance pads with benches, bike racks and round flower beds at the two mapped
faculty entrances (Треньорски факултет, Клуб по катерене и алпинизъм)."""
import math

import numpy as np
import shapely
from ks import D, ground, rng, surfaces

# --------------------------------------------------------------- helpers
# Cell files stand alone: these helpers are copied into each file, never imported.

def _rot_rect(cx, cy, w, d, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def _rect_area(cx, cy, w, d, rot):
    return shapely.geometry.Polygon(_rot_rect(cx, cy, w, d, rot))


def _circle_area(cx, cy, r, n=24):
    return shapely.geometry.Polygon(
        [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)])


def _path(m, pts, width, dz=.08, mat="gravel", color="#c9baa0"):
    # dz .08: above the grass drape (+.06), below the pads (+.10 and up);
    # tan tint so the worn path reads as dirt, not concrete
    m.ribbon(mat, pts, width, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _pad(m, cx, cy, w, d, rot=0.0, dz=.13, mat="paving_slab", color=None):
    m.drape(mat, _rect_area(cx, cy, w, d, rot), dz, 2, color)


def _disc(m, mat, cx, cy, r, dz, color=None, n=24):
    ring = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.polygon(mat, ring, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _bed(m, cx, cy, r, h=.28, kw=.13, n=18):
    """Round kerbed flower bed."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    outer = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in t]
    inner = [(cx + (r - kw) * math.cos(a), cy + (r - kw) * math.sin(a)) for a in t]
    z0 = ground(cx, cy) - .06
    m.prism("kerb", outer, z0, z0 + h, holes=[inner], color="#c6c2b8")
    m.polygon("soil", inner, z0 + h - .07)


# --------------------------------------------------------------- the cell
# r2264019 (university, 3 floors, 13173 m2) has two courtyard holes:
#   A ~ (4941..4968, -3479..-3441)   B ~ (4944..4969, -3430..-3412)
# mapped entrances (poi, edge + distance along it):
#   Треньорски факултет        (4987.2,-3433.6)  faces ESE  (normal 0.99,-0.11)
#   Клуб по катерене НСА       (4908.6,-3493.0)  faces W    (normal -1.00,0.08)
# parking lot (4812..4871, -3456..-3413); service road N-S at x 4876..4886.

def build(cell, m, lod):
    # worn paths through the two courtyards
    _path(m, [(4943.5, -3471.5), (4950.0, -3465.0), (4957.0, -3457.0), (4963.5, -3449.5)], 2.0)
    _path(m, [(4948.0, -3413.5), (4955.0, -3419.5), (4963.0, -3425.5)], 1.8)
    # parking lot -> climbing club entrance, across the service road
    _path(m, [(4869.0, -3430.0), (4881.0, -3440.0), (4895.0, -3465.0), (4905.0, -3485.0),
              (4907.0, -3491.5)], 2.0)
    # entrance pads
    _pad(m, 4989.2, -3433.8, 4.5, 3.2, rot=-6, dz=.13)     # Треньорски факултет, on grass
    _pad(m, 4906.8, -3492.8, 4.0, 3.0, rot=175, dz=.13)    # climbing club, on yard

    if lod:
        return

    # round flower beds in the courtyards
    _bed(m, 4952.0, -3455.0, 1.7)
    _bed(m, 4958.0, -3422.0, 1.4)


def place(cell):
    r = rng(cell, "place")

    def gz(x, y, dz=.06):
        return ground(x, y) + dz

    # Треньорски факултет entrance: info board, bench, bike racks, bin, shrubs
    yield "furniture/info_board", 4988.1, -3433.9, gz(4988.1, -3433.9, .13), -6, 1.0
    yield "furniture/bench", 4990.8, -3431.6, gz(4990.8, -3431.6, .13), 174, 1.0
    for x, y in ((4991.6, -3436.2), (4992.5, -3435.3), (4993.4, -3434.4)):
        yield "furniture/bike_rack", x, y, gz(x, y), 84, 1.0
    yield "furniture/bin_steel", 4989.6, -3437.4, gz(4989.6, -3437.4), r.uniform(0, 360), 1.0
    yield "trees/shrub", 4988.2, -3436.6, gz(4988.2, -3436.6), r.uniform(0, 360), .80
    yield "trees/shrub", 4990.6, -3437.8, gz(4990.6, -3437.8), r.uniform(0, 360), .70
    # climbing club entrance: bench, bike racks (south of the facade, on the pad)
    yield "furniture/bench", 4905.2, -3495.2, gz(4905.2, -3495.2, .13), 56, 1.0
    for x, y in ((4905.7, -3492.3), (4906.8, -3494.1)):
        yield "furniture/bike_rack", x, y, gz(x, y), 95, 1.0
    # courtyard A: benches, bike rack, bin, shrubs in the bed
    yield "furniture/bench", 4949.0, -3461.0, gz(4949.0, -3461.0), 60, 1.0
    yield "furniture/bench", 4956.5, -3463.5, gz(4956.5, -3463.5), 235, 1.0
    yield "furniture/bike_rack", 4960.5, -3452.5, gz(4960.5, -3452.5), 90, 1.0
    yield "furniture/bin_steel", 4952.5, -3457.5, gz(4952.5, -3457.5), r.uniform(0, 360), 1.0
    yield "trees/shrub", 4951.3, -3455.5, ground(4951.3, -3455.5) + .18, r.uniform(0, 360), .60
    yield "trees/shrub", 4952.9, -3454.5, ground(4952.9, -3454.5) + .18, r.uniform(0, 360), .55
    # courtyard B: bench, bike rack, shrubs
    yield "furniture/bench", 4952.0, -3417.0, gz(4952.0, -3417.0), 90, 1.0
    yield "furniture/bike_rack", 4960.5, -3423.5, gz(4960.5, -3423.5), 0, 1.0
    yield "trees/shrub", 4957.5, -3422.5, ground(4957.5, -3422.5) + .18, r.uniform(0, 360), .60
    yield "trees/shrub", 4958.7, -3421.5, ground(4958.7, -3421.5) + .18, r.uniform(0, 360), .55
    # trees: one at each entrance, two in the courtyards, two on the grass strip
    # between the campus road and the west wing of the university building
    for name, x, y, s in (("trees/lime", 4994.5, -3430.5, .90), ("trees/maple", 4944.0, -3464.5, .75),
                          ("trees/lime", 4963.0, -3416.5, .80), ("trees/maple", 4872.0, -3468.0, .80),
                          ("trees/lime", 4889.0, -3484.0, .85)):
        yield name, x, y, gz(x, y), r.uniform(0, 360), s