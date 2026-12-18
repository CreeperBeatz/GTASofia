"""c42_20 (Suhata Reka): the diagonal tram corridor neighbourhood.

The cell is crossed SW->NE by the tram line; the old one-storey row sits at the
south edge and bl. 6 (the long diagonal slab) in the middle. What is missing on
the ground: paving at bl. 6's six staircase entrances, a worn footpath along the
front yard between the row and bl. 6 (it links the bus stop to every staircase),
and a desire-line path across the big grass wedge north of the tram. All of it
is draped only on open land, so nothing lands in a lane or on a building.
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

# bl. 6 (w166205751): the six staircase entrances on the NW long face, and the
# outward normal of that face. Apron centre = entrance point + normal * 2.3 m.
_ENTS = [(6649.5, 2454.2), (6667.5, 2458.7), (6686.0, 2463.3),
         (6703.4, 2467.6), (6722.0, 2472.2), (6740.4, 2476.8)]
_N = (-0.241, 0.971)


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
    # worn footpath along bl. 6's front yard: from the bus-stop end of the strip,
    # past every staircase entrance, to the service-road corner
    worn = [_strip([(6644, 2481), (6646, 2470), (6652, 2462), (6668, 2461),
                    (6690, 2466), (6712, 2472), (6732, 2477), (6750, 2482)], 1.6),
            # desire line across the grass wedge north of the tram
            _strip([(6642, 2538), (6668, 2549), (6698, 2556), (6728, 2562), (6758, 2568)], 1.5),
            # short spur from the wedge path towards bl. 54's east end
            _strip([(6668, 2549), (6660, 2558), (6650, 2564)], 1.2)]
    # concrete aprons at the six staircase entrances
    aprons = [Point(x + _N[0] * 2.3, y + _N[1] * 2.3).buffer(2.2, resolution=1)
              for x, y in _ENTS]
    # apron at the community centre's door (w245714411, south face)
    aprons.append(Point(6797, 2467).buffer(2.0, resolution=1))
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
    r = rng(cell, "c42")
    want = [("furniture/bench", 6652, 2465, 194), ("furniture/bin_steel", 6656, 2466, 0),
            ("furniture/bench", 6677, 2463, 194), ("furniture/bench", 6713, 2472, 194),
            ("furniture/bin_steel", 6695, 2469, 0),
            ("furniture/bench", 6668, 2551, 14), ("furniture/bench", 6710, 2560, 14),
            ("furniture/bench", 6750, 2567, 14),
            ("furniture/bin_steel", 6664, 2552, 0), ("furniture/bin_steel", 6746, 2566, 0)]
    for name, x, y, rot in want:
        s = _spot(x + r.uniform(-.3, .3), y + r.uniform(-.3, .3), sf, rot + r.uniform(-8, 8))
        if s:
            yield name, s[0], s[1], s[2], s[3], 1.0