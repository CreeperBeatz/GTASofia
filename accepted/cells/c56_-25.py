"""c56_-25: the tennis club "Черешите" with its clay courts and the open pool basin on the west,
the service road with two СБА bus stops, a car-wash + shop row and old houses along Самоковско
шосе. The generic modules draw the courts, the water, the asphalt and the trees but leave the
open ground bare, so this file adds: a paved deck around the pool basin, worn dirt paths from
the pavement to the courts and round the clay courts to the pool, a bench at the courts' east
edge, bench + bin at the bus stop (the stop is mapped with bin=yes), and a gravel pad that
settles the little utility shed.
Heights: grass/yard underneath is 0.06, water -0.6, pavement 0.13, so worn dirt at 0.10,
deck and pads at 0.12-0.13.
"""
import math
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import ground, surfaces

SOIL_DZ = 0.10          # worn dirt across grass/yard
DECK_DZ = 0.13          # paved deck around the pool (pavement height)
PAD_DZ = 0.12           # gravel pad under the shed

POOL = (9417.2, -6575.5)          # centre of the water basin
SHED = (9563.6, -6479.95)         # m2956413520

# worn dirt: pavement -> courts, then round the courts' east edge down to the pool deck
PATHS = [
    ([(9434.0, -6452.0), (9440.0, -6460.0), (9444.0, -6467.0)], 1.5),
    ([(9444.0, -6467.0), (9447.0, -6500.0), (9446.0, -6540.0), (9440.0, -6565.0), (9430.0, -6576.0)], 1.3),
    ([(9430.0, -6576.0), (9424.0, -6580.0)], 1.2),
]


def _strip(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2)


def _keep_out(cell):
    sf = surfaces(cell)
    return unary_union([sf[k] for k in ("building", "carriageway", "water") if k in sf])





def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    out = _keep_out(cell)
    soil = unary_union([_strip(pts, w) for pts, w in PATHS]).difference(out.buffer(0.3))
    if not soil.is_empty:
        m.drape("soil", soil, SOIL_DZ, step)
    # paved deck around the pool basin, minus the water itself
    deck = Point(POOL).buffer(16.0, resolution=16)
    water = None
    sf = surfaces(cell)
    if "water" in sf:
        water = sf["water"]
    deck = deck.difference(unary_union([water] if water is not None else []).buffer(0.2)).difference(out.buffer(0.3))
    if not deck.is_empty:
        m.drape("paving_slab", deck, DECK_DZ, step)
    pads = Point(SHED).buffer(5.0, resolution=12).difference(out.buffer(0.3))
    if not pads.is_empty:
        m.drape("gravel", pads, PAD_DZ, step)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    # bench at the courts' east edge, facing the clay
    yield "furniture/bench", 9449.0, -6520.0, g(9449.0, -6520.0) + 0.06, 265, 1.0
    # bench and bin at the bus stop (mapped bin=yes on 1503)
    yield "furniture/bench", 9429.5, -6434.0, g(9429.5, -6434.0) + 0.13, 250, 1.0
    yield "furniture/bin_steel", 9431.5, -6432.5, g(9431.5, -6432.5) + 0.13, 70, 1.0
    # bench on the pool deck, looking at the water
    yield "furniture/bench", 9429.0, -6577.0, g(9429.0, -6577.0) + 0.13, 235, 1.0