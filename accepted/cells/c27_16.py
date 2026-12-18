"""c27_16 — the 1930s brick rows around Хаджи Димитър / Аксаков / Васил Левски and
the small gardens by the СУ metro station. Courtyard life: worn gravel paths through
the gaps between the rows, two clotheslines, paving slabs across the gardens,
a few shrubs and bins by the metro entrances.

All geometry is cell-local detail; the buildings themselves come from gen/arch."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng

# ---------------------------------------------------------------- helpers (standalone)
def _courtyard_paths(m, cell, segs, mat="gravel", dz=.09, w=1.5):
    """Worn footpaths: buffers of polylines draped on the ground, cut where buildings stand."""
    cut = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    for pts in segs:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).difference(cut)
        if g.is_empty:
            continue
        m.drape(mat, g, dz=dz, step=2)

def _clothesline(m, p, q, h=2.05):
    """Two wooden posts and a sagging line with a couple of faded sheets of laundry."""
    r = rng(p, q, "line")
    za, zb = ground(*p), ground(*q)
    for (x, y), z in ((p, za), (q, zb)):
        m.tube("wood", [(x, y, z - .1), (x, y, z + h)], .045, 6, "#7a6a55")
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (za + zb) / 2 + h - .14)
    m.tube("metal", [(p[0], p[1], za + h), mid, (q[0], q[1], zb + h)], .012, 4, "#8f9294")
    for t, wd, ht, col in ((.28, .62, .80, "#c9c4b4"), (.62, .55, .95, "#aeb6ba"), (.47, .48, .66, "#c4a99a")):
        if r.random() < .25:
            continue
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        z = za + (zb - za) * t + h - .12
        dx, dy = (q[0] - p[0]) * .06, (q[1] - p[1]) * .06
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z - ht), (x - dx, y - dy, z - ht), col)

# ---------------------------------------------------------------- geometry
COURTS = [                                       # worn paths through the block interiors
    [(3604, 1610), (3618, 1618), (3632, 1626), (3646, 1634), (3656, 1644)],   # Хаджи Димитър row
    [(3640, 1668), (3652, 1660), (3662, 1660), (3674, 1656), (3686, 1650)],   # Аксаков row
    [(3672, 1608), (3684, 1620), (3696, 1634), (3708, 1650), (3718, 1664)],   # Васил Левски row
    [(3646, 1634), (3652, 1644), (3652, 1656)],                               # cross link
]
GARDEN = [                                       # slabs across the two gardens by the metro
    [(3714, 1768), (3728, 1774), (3742, 1780)],
    [(3720, 1792), (3734, 1786), (3748, 1782)],
]
LINES = [((3658, 1618), (3668, 1626)), ((3626, 1624), (3636, 1620))]

def build(cell, m, lod):
    _courtyard_paths(m, cell, COURTS, mat="gravel", dz=.09, w=1.5)
    _courtyard_paths(m, cell, GARDEN, mat="paving_slab", dz=.10, w=1.2)
    for p, q in LINES:
        _clothesline(m, p, q)

# ---------------------------------------------------------------- props
SHRUBS = [(3716, 1782), (3730, 1780), (3744, 1766), (3722, 1788), (3737, 1772)]
BINS = [(3737, 1731), (3761, 1677), (3734, 1776)]

def place(cell):
    r = rng(cell, "detail")
    for x, y in SHRUBS:
        yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), .8 + .4 * r.random()
    for i, (x, y) in enumerate(BINS):
        yield "furniture/bin_steel", x, y, ground(x, y) + .09, 40. * i + 15, 1.0