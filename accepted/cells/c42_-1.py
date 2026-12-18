"""c42_-1 — the quiet end of Dimitar Mollov: two low offices, the 28Б corner block
and the forest edge. The data already carries the dirt path into the wood, the
pavement at the bend and five benches, so this file only adds the small things a
real corner collects: a worn link from the benches to the forest path, a little
paved look-out at the path head, bins, a bike rack and one bench facing the trees.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- what the ground modules lay at, dz above terrain (docs/CONTRACT.md)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and g.covers(p):
            return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", .0)


def _path(m, cb, pts, w, mat="soil", dz=.09, step=2):
    g = LineString(pts).buffer(w / 2).intersection(cb)
    if g.is_empty:
        return
    m.drape(mat, g, dz=dz, step=step)


def _pad(m, sf, cb, pts, r, mat="paving", dz=.16, step=2):
    g = (Point(pts[0]) if len(pts) == 1 else LineString(pts)).buffer(r).intersection(cb)
    for k in ("building", "carriageway", "tram_bed", "water"):
        q = sf.get(k)
        if q is not None:
            g = g.difference(q)
    if g.is_empty:
        return
    m.drape(mat, g, dz=dz, step=step)


def build(cell, m, lod):
    if lod >= 2:
        return
    sf = surfaces(cell)
    cb = cell_box(cell)

    # worn link: bench corner -> the footpath that dives into the wood
    _path(m, cb, [(6774, -1667), (6766, -1672)], 2.0)
    # small paved look-out where the forest path starts
    _pad(m, sf, cb, [(6765, -1673)], 2.6, mat="paving_slab")


def place(cell):
    sf = surfaces(cell)
    items = [
        # name, x, y, rot (seated person faces this way), scale
        ("bench", 6772, -1666, 200, 1.0),          # facing the trees
        ("bin_steel", 6786, -1664, 20, 1.0),
        ("bin_steel", 6781, -1656, 130, 1.0),
        ("bike_rack", 6790, -1660, 90, 1.0),
    ]
    for name, x, y, rot, sc in items:
        if RO.in_lane(x, y) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/" + name, x, y, _z(sf, x, y), rot, sc