"""c12_28 – бл. 366 (Krum Khristov street side) and the 1964 depot yard.

Worn-soil paths where residents walk between the five staircases of бл. 366 and its
parking, worn patches in the old depot yard, benches and a bin by the stairwells.
Standalone: helpers copied here, no imports from other cell files.
"""
from shapely.geometry import Point, LineString
from ks import rng, ground, surfaces
from ks import roads as RO

# ---- sizes (m) ---------------------------------------------------------------
PATH_W = 1.4            # half width of a worn path strip
SOIL_DZ = 0.08          # soil just over the 6 cm yard/grass drape (>= 2 cm gap)
STEP = 2.0

_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "playground": .06, "pitch": .04}
_OK = ("grass", "yard", "pavement", "path_paved", "path_unpaved", "playground", "pitch")


def _spot(cell, x, y):
    """(x, y, z) when the point stands on a placeable surface and out of a traffic lane."""
    if RO.in_lane(x, y):
        return None
    for c in _OK:
        g = surfaces(cell).get(c)
        if g is not None and g.contains(Point(x, y)):
            return x, y, float(ground(x, y)) + _DZ.get(c, .05)
    return None


def _path(m, pts, w=PATH_W):
    m.drape("soil", LineString(pts).buffer(w, resolution=6), SOIL_DZ, step=STEP)


def _blob(m, x, y, r=1.2):
    m.drape("soil", Point(x, y).buffer(r, resolution=8), SOIL_DZ, step=STEP)


def build(cell, m, lod):
    if lod >= 1:
        step = 4.0
    else:
        step = STEP
    # ---- worn path along the five entrances of бл. 366 (facade 3.5 m out)
    if lod < 2:
        _path(m, [(700.0, 4023.0), (718.0, 4030.0), (735.0, 4036.5), (752.5, 4043.0), (771.0, 4050.0)])
    # ---- worn spots in the depot yard south-west of the block
    if lod < 2:
        _path(m, [(622.0, 4060.0), (627.0, 4050.0), (640.0, 4048.0)], w=0.8)
    # ---- bare soil where people stand at doors and benches
    for x, y in ((701.4, 4023.7), (718.1, 4029.9), (735.3, 4036.3), (752.7, 4042.8), (770.5, 4049.4)):
        _blob(m, x, y, 1.3)
    return m


def place(cell):
    r = rng(cell, "c12_28furniture")
    # benches towards the facade (it faces 110 deg), one bin and a trash bag by the stairs
    spots = [(752.7, 4042.8, 110.0), (758.0, 4046.0, 105.0), (738.0, 4036.0, 112.0)]
    for x, y, rot in spots:
        s = _spot(cell, x, y)
        if not s:
            continue
        x, y, z = s
        yield "furniture/bench", x, y, z, rot + r.uniform(-5, 5), 1.0
    s = _spot(cell, 753.6, 4042.0)
    if s:
        yield "furniture/bin_steel", s[0], s[1], s[2], r.uniform(0, 360), 1.0
    s = _spot(cell, 737.2, 4036.8)
    if s:
        yield "furniture/bin_steel", s[0], s[1], s[2], r.uniform(0, 360), 1.0
    s = _spot(cell, 719.0, 4030.6)
    if s:
        yield "furniture/trashbag", s[0], s[1], s[2], r.uniform(0, 360), 0.9