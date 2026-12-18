"""c43_20 (Suhata Reka east): the tram-bend neighbourhood with the water channel.

Blocks bl. 109/110 stand with a green gap between them, bl. 112 fronts a narrow
grass strip, and the channel runs north-south on the east. What is missing on the
ground: a worn footpath through the bl. 109-110 gap and along bl. 112's front
(the mapped pavement stops short), aprons at the Minimart and at the little
retail pavilion, and a few benches by the two bus stops. Everything is draped
only on open land and stays clear of the channel and the tram corridor.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import ground, rng, surfaces
from ks import roads as R

PAVE_DZ = 0.13          # same height as the mapped path_paved / pavement
WORN_DZ = 0.075         # worn dirt path: a little above the grass (0.06), never below it

BUSY = ("building", "carriageway", "tram_bed", "pavement", "path_paved", "steps",
        "parking", "water", "pitch", "playground", "wood", "flowerbed", "cycleway")
OPEN = ("grass", "yard", "bare", "industrial")


def _u(gs):
    gs = [g for g in gs if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else shapely.Polygon()


def _open_land(sf):
    """Ground a new path may be laid on: not built, not already paved."""
    return _u([sf[k] for k in OPEN if k in sf]).difference(_u([sf[k] for k in BUSY if k in sf]))


def _strip(pts, w):
    return LineString(pts).buffer(w / 2.0, cap_style=2, join_style=2)


def build(cell, m, lod):
    sf = surfaces(cell)
    land = _open_land(sf)
    if land.is_empty:
        return
    # worn footpath through the green gap between bl. 109 and bl. 110,
    # down to the yard behind bl. 112
    worn = [_strip([(6851, 2441), (6857, 2447), (6862, 2455), (6863, 2465),
                    (6860, 2477), (6857, 2487), (6856, 2492)], 1.6),
            # worn line along bl. 112's front grass strip, from the retail
            # pavilion's corner east to the pavement end
            _strip([(6813, 2522), (6822, 2526), (6834, 2527), (6846, 2527), (6854, 2526)], 1.4)]
    # concrete aprons: Minimart on bl. 111's south face, retail pavilion corner
    aprons = [Point(6889, 2495).buffer(1.8, resolution=1),
              Point(6814, 2520).buffer(2.0, resolution=1)]
    step = 4 if lod == 0 else 16
    for g in worn:
        q = g.intersection(land)
        if q.area > 6:
            m.drape("gravel", q, WORN_DZ, step, "#cfc9bd")
    for g in aprons:
        q = g.intersection(land)
        if q.area > 3:
            m.drape("paving_slab", q, PAVE_DZ, step, "#b9b4a8")


def _spot(x, y, sf, rot):
    """A prop stand: pushed out of the lane, off the built ground, on open land."""
    x, y = R.push_out(x, y, 0.8)
    if R.in_lane(x, y, 0.25):
        return None
    p = Point(x, y)
    if _u([sf[k] for k in ("building", "carriageway", "tram_bed", "water", "parking")
           if k in sf]).contains(p):
        return None
    z = ground(x, y) + (0.13 if _u([sf[k] for k in ("pavement", "path_paved", "steps") if k in sf]).contains(p) else 0.0)
    return x, y, z, rot


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "c43")
    want = [("furniture/bench", 6830, 2576, 14), ("furniture/bin_steel", 6833, 2577, 0),
            ("furniture/bench", 6836, 2527, 0),
            ("furniture/bin_steel", 6855, 2491, 0),
            ("furniture/bench", 6987, 2562, 196), ("furniture/bin_steel", 6990, 2568, 0)]
    for name, x, y, rot in want:
        s = _spot(x + r.uniform(-.3, .3), y + r.uniform(-.3, .3), sf, rot + r.uniform(-8, 8))
        if s:
            yield name, s[0], s[1], s[2], s[3], 1.0