"""c41_20 (Suhata Reka, west end): the tram-line neighbourhood.

What this cell still misses on the ground: a worn footpath across the green wedge
between the tram and bl. 52, concrete aprons at the two street shops, and a couple
of benches by the tram stop - nobody mapped those, so the yard reads as raw dirt.
Nothing is placed in a traffic lane and nothing duplicates the mapped stops/bins.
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
    # worn footpaths across the green wedge south of the tram and towards bl. 52
    worn = [_strip([(6455, 2505), (6470, 2525), (6492, 2546)], 1.6),
            _strip([(6520, 2516), (6540, 2534), (6562, 2548)], 1.4),
            _strip([(6436, 2496), (6446, 2512), (6452, 2528)], 1.2)]
    # concrete aprons at the two street shops (hardware store, kiosk pavilion)
    aprons = [Point(6516, 2432).buffer(2.6, resolution=1), Point(6560, 2452).buffer(2.2, resolution=1),
              Point(6588, 2462).buffer(2.0, resolution=1)]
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
    if _u([sf[k] for k in BUSY[:2] if k in sf]).contains(p):
        return None
    z = ground(x, y) + (0.13 if _u([sf[k] for k in ("pavement", "path_paved", "steps") if k in sf]).contains(p) else 0.0)
    return x, y, z, rot


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "c41")
    want = [("furniture/bench", 6452, 2466, 0), ("furniture/bench", 6464, 2466, 0),
            ("furniture/bin_steel", 6446, 2467, 0), ("furniture/bench", 6590, 2514, 90),
            ("furniture/bin_steel", 6597, 2514, 0), ("furniture/bench", 6489, 2543, 200),
            ("furniture/bin_steel", 6497, 2545, 0)]
    for name, x, y, rot in want:
        s = _spot(x + r.uniform(-.3, .3), y + r.uniform(-.3, .3), sf, rot + r.uniform(-8, 8))
        if s:
            yield name, s[0], s[1], s[2], s[3], 1.0