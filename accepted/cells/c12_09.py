"""Street-level detail for c12_09 (ж.к. Хиподрума, west half): worn dirt paths across the
park lawns and the blk.110 forecourt, the little children's corner the map marks at the
park's west edge by the pitch, and the ДГ №134 yard inside its fence (path, sand box,
swing and slide, a bench for the adults). Heights from ground(); everything stays out of
the traffic lanes and off the buildings."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, Building, ground, rng, surfaces, cell_box
from ks import roads as R

WORN_DZ = .085                      # worn dirt over grass/yard (their drape is .06)
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OPEN = ("yard", "grass", "playground", "path_paved", "pavement", "wood", "pitch", "industrial")
_HS = {}


def _hs(cell):
    """Buildings (any cell!) shrunk 0.3 m: nothing of mine may stand inside them."""
    g = _HS.get(cell)
    if g is None:
        near = sbox(*D.cells[cell]["bounds"]).buffer(30)
        g = _HS[cell] = shapely.union_all([Building(b).poly().buffer(-.3) for b in D.buildings
                                           if Building(b).poly().intersects(near)])
    return g


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(p): return k
    return None


def _clear(sf, x, y, want=_OPEN, rmax=2.4):
    """(x, y) nudged to the nearest spot on an open surface, clear of buildings and lanes."""
    hs = _hs(cell_of(x, y))
    if _cls(sf, x, y) in want and not R.in_lane(x, y) and not hs.contains(Point(x, y)): return x, y
    for rr in np.arange(.3, rmax, .3):
        for a in np.arange(0, 2 * math.pi, math.pi / 6):
            qx, qy = x + rr * math.cos(a), y + rr * math.sin(a)
            if _cls(sf, qx, qy) in want and not R.in_lane(qx, qy) and not hs.contains(Point(qx, qy)):
                return qx, qy
    return None


def cell_of(x, y):
    from ks.data import cell_at
    return cell_at(x, y)


def _worn(m, sf, pts, width=1.2):
    """A footpath worn into the grass: clipped clear of roads and buildings, draped 2.5 cm
    above the grass so nothing flickers, and only where it is longer than a couple of steps."""
    bad = unary_union([sf[k] for k in _BLOCK if sf.get(k) is not None])
    q = LineString(pts).difference(bad.buffer(.15)) if not bad.is_empty else LineString(pts)
    for g in getattr(q, "geoms", [q]):
        if g.geom_type == "LineString" and g.length > 1.5:
            m.ribbon("soil", list(g.coords), width, lambda xs, ys: ground(xs, ys) + WORN_DZ, color="#b9ae9e")


def _sandbox(m, x, y, ang, w=2.2, d=1.6):
    """Low boarded sand box: four planks and sand inside, as in every Sofia yard."""
    z = float(ground(x, y))
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    wood = "#8a6f52"
    t = .06
    for su, sv, du, dv in ((w, t, 0, -(d / 2 - t / 2)), (w, t, 0, d / 2 - t / 2),
                           (t, d, -(w / 2 - t / 2), 0), (t, d, w / 2 - t / 2, 0)):
        cx, cy = x + ca * du - sa * dv, y + sa * du + ca * dv
        m.box("wood", (cx, cy, z + .14), (su, sv, .26), rot=ang, color=wood)
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v)
            for u, v in ((-(w / 2 - t), -(d / 2 - t)), (w / 2 - t, -(d / 2 - t)),
                         (w / 2 - t, d / 2 - t), (-(w / 2 - t), d / 2 - t))]
    m.polygon("sand", ring, z + .10, color="#c09a66")


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "cells")

    # ---- worn paths: park shortcuts and forecourts, all clipped off the asphalt
    _worn(m, sf, [(703, 226), (716, 240), (724, 250), (736, 262), (748, 274)], 1.2)   # crossing from the Връх Тумба corner to Garden Dinner
    _worn(m, sf, [(664, 306), (670, 314), (676, 320)], 1.0)                           # pavement to the kindergarten fence
    _worn(m, sf, [(660, 250), (656, 240), (654, 230)], 1.0)                           # blk.110 door towards the south footway
    _worn(m, sf, [(766, 252), (770, 236), (774, 220), (776, 209)], 1.1)               # pitch edge to the children's corner in the wood

    # ---- ДГ №134 yard (fence 635-730, 320-393): loop path from the gate to both doors
    _worn(m, sf, [(676, 321), (682, 332), (690, 344), (698, 356)], 1.1)
    _worn(m, sf, [(682, 332), (672, 340), (664, 344)], 1.0)                           # branch to the play corner

    # ---- children's corner at the park's west edge (map point 776,208, in the wood)
    q = _clear(sf, 776, 208, ("wood", "grass", "pitch"))
    if q:
        x, y = q
        pad = Point(x, y).buffer(2.6, resolution=8).intersection(
            unary_union([sf[k] for k in ("wood", "grass", "pitch") if sf.get(k) is not None]))
        if not pad.is_empty:
            m.drape("gravel", pad, .08, 2, "#c9c2b4")
        _sandbox(m, x + 1.2, y - 1.4, 20)

    # ---- kindergarten play corner
    q = _clear(sf, 663, 344)
    if q: _sandbox(m, q[0], q[1], 65)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")

    # children's corner by the pitch: a swing under the trees
    q = _clear(sf, 776, 208, ("wood", "grass"))
    if q:
        yield "furniture/swing", q[0] - 1.1, q[1] + .6, float(ground(q[0], q[1])) + .06, 115 + r.uniform(-15, 15), 1.0

    # kindergarten yard: swing, slide, bench for the supervisors
    q = _clear(sf, 669, 349)
    if q:
        yield "furniture/swing", q[0], q[1], float(ground(q[0], q[1])) + .06, 80 + r.uniform(-10, 10), 1.0
    q = _clear(sf, 674, 344)
    if q:
        yield "furniture/slide", q[0], q[1], float(ground(q[0], q[1])) + .06, 250 + r.uniform(-15, 15), 1.0
    q = _clear(sf, 678, 338)
    if q:
        yield "furniture/bench", q[0], q[1], float(ground(q[0], q[1])) + .06, 20 + r.uniform(-6, 6), .95

    # a bench at the pitch's north-west corner, facing the pitch
    q = _clear(sf, 766, 255, ("grass",))
    if q:
        yield "furniture/bench", q[0], q[1], float(ground(q[0], q[1])) + .06, 200 + r.uniform(-8, 8), .95