"""c26_17 — the government quarter west of the National Assembly: BAN palace,
Synodal Palace, the embassies and the small park (wood) along 6-ти септември.
Detail: a worn gravel path through the wood, a paved semicircle around the
Борис Христов bust, benches and a bin along the path.

Standalone file: helpers are copied, nothing is imported from other cell files."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng

# ---------------------------------------------------------------- helpers (standalone)
def _paths(m, cell, segs, mat="gravel", dz=.09, w=1.3):
    cut = shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])
    for pts in segs:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).difference(cut)
        if g.is_empty:
            continue
        m.drape(mat, g, dz=dz, step=2)

# ---------------------------------------------------------------- geometry
WOOD_PATH = [                                    # through the park along 6-ти септември
    (3472, 1992), (3500, 1978), (3528, 1986), (3556, 1972), (3578, 1960),
]
BUST = (3571.4, 1968.6)                          # mapped memorial point

def build(cell, m, lod):
    _paths(m, cell, [WOOD_PATH], mat="gravel", dz=.09, w=1.3)
    # paved semicircle in front of the bust
    g = Point(*BUST).buffer(3.2, resolution=10).difference(
        shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)]))
    m.drape("paving_slab", g, dz=.10, step=2)

# ---------------------------------------------------------------- props
BENCHES = [(3520, 1990, 270), (3540, 1978, 200), (3552, 1966, 160), (3566.5, 1963, 45)]

def place(cell):
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, ground(x, y) + .09, rot, 1.0
    yield "furniture/bin_steel", 3568.5, 1965.5, ground(3568.5, 1965.5) + .10, 100, 1.0