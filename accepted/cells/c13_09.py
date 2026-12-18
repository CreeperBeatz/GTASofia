"""Street-level detail for c13_09 (ж.к. Хиподрума, east half): worn dirt paths across the
courtyard lawns between the Юнак/Емине rows and towards the memorial square, the two
vending machines against the wall by the south end of Отечество, and the bust of
Капитан Петко войвода the map puts on the pavement by w914297539. Heights from ground();
nothing in the traffic lanes, nothing inside the buildings."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, Building, ground, rng, surfaces, cell_box
from ks import roads as R

WORN_DZ = .085
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OPEN = ("yard", "grass", "playground", "path_paved", "pavement", "wood", "pitch", "industrial")
_HS = {}


def cell_of(x, y):
    from ks.data import cell_at
    return cell_at(x, y)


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


def _worn(m, sf, pts, width=1.2):
    bad = unary_union([sf[k] for k in _BLOCK if sf.get(k) is not None])
    q = LineString(pts).difference(bad.buffer(.15)) if not bad.is_empty else LineString(pts)
    for g in getattr(q, "geoms", [q]):
        if g.geom_type == "LineString" and g.length > 1.5:
            m.ribbon("soil", list(g.coords), width, lambda xs, ys: ground(xs, ys) + WORN_DZ, color="#b9ae9e")


def _vending(m, x, y, ang, kind):
    """One vending machine (0.78 x 0.68 x 1.88 m), front towards `ang`, on a small pad."""
    z = float(ground(x, y))
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v: (x + ca * u - sa * v, y + sa * u + ca * v)
    w, d, h = .78, .68, 1.88
    body = "#4d5a52" if kind == "coffee" else "#5a5e63"
    m.box("concrete", (x, y, z + .05), (d + .3, w + .3, .1), rot=ang)
    m.box("metal", (x, y, z + .1 + h / 2), (d, w, h), rot=ang, color=body)
    # glass front, 2 cm out from the body
    z0, z1 = z + .45, z + 1.72
    m.quad("glass_shop", (*P(d / 2 + .02, -(w / 2 - .1)), z0), (*P(d / 2 + .02, w / 2 - .1), z0),
           (*P(d / 2 + .02, w / 2 - .1), z1), (*P(d / 2 + .02, -(w / 2 - .1)), z1))
    m.box("metal_dark", (*P(.02, 0), z + h + .13), (d + .12, w + .08, .06), rot=ang, color="#3a3d40")


def _bust(m, x, y, ang):
    """Bronze bust on a stone pedestal, plaque side towards `ang`."""
    z = float(ground(x, y))
    m.box("stone", (x, y, z + .5), (.52, .52, 1.0), rot=ang, color="#a9a49b")
    m.box("stone", (x, y, z + 1.03), (.6, .6, .06), rot=ang, color="#b3aea5")
    bronze = "#6a5a42"
    m.box("metal_dark", (x, y, z + 1.31), (.34, .46, .5), rot=ang, color=bronze)     # shoulders
    m.box("metal_dark", (x, y, z + 1.66), (.22, .2, .24), rot=ang, color=bronze)     # head
    a = math.radians(ang)
    px, py = x + math.cos(a) * .27, y + math.sin(a) * .27
    m.quad("metal", (px - math.sin(a) * .12, py + math.cos(a) * .12, z + .58),
           (px + math.sin(a) * .12, py - math.cos(a) * .12, z + .58),
           (px + math.sin(a) * .12, py - math.cos(a) * .12, z + .82),
           (px - math.sin(a) * .12, py + math.cos(a) * .12, z + .82), color="#8c8474")


def build(cell, m, lod):
    sf = surfaces(cell)

    # ---- worn paths across the courtyard lawns
    _worn(m, sf, [(922, 210), (926, 220), (921, 228)], 1.1)                 # between the Юнак rows
    _worn(m, sf, [(926, 220), (936, 222)], 1.0)
    _worn(m, sf, [(889, 313), (887, 322), (886, 330)], 1.1)                 # blk.128 door to the memorial square
    _worn(m, sf, [(856, 384), (850, 377), (845, 373)], 1.1)                 # south row to the little playground
    _worn(m, sf, [(935, 334), (920, 336), (905, 337), (893, 336)], 1.0)     # along the middle row towards the square

    # ---- vending machines against the wall at the south end of Отечество (map points 956,203/204)
    for (vy, kind) in ((204.3, "coffee"), (202.8, "drinks")):
        q = _clear(sf, 956.4, vy, ("yard", "pavement"))
        if q: _vending(m, q[0], q[1], 0, kind)

    # ---- bust of Капитан Петко войвода on the pavement (map point 936,284)
    q = _clear(sf, 935.6, 283.2, ("pavement", "yard"))
    if q: _bust(m, q[0], q[1], 250)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")

    # the memorial statue itself: the map point (884,334) falls inside the footprint of
    # blk.128, so the furniture module skips it; stand it on the yard strip beside the wall
    q = _clear(sf, 885.8, 333.8, ("yard", "pavement"))
    if q:
        yield "furniture/statue", q[0], q[1], float(ground(q[0], q[1])) + .06, 135 + r.uniform(-8, 8), 1.0

    # benches around the memorial square (the memorial itself is a statue prop)
    q = _clear(sf, 888, 336.5)
    if q:
        yield "furniture/bench", q[0], q[1], float(ground(q[0], q[1])) + .06, 235 + r.uniform(-8, 8), .95
    q = _clear(sf, 890.5, 334.5)
    if q:
        yield "furniture/bench", q[0], q[1], float(ground(q[0], q[1])) + .06, 275 + r.uniform(-8, 8), .95

    # a bench by the bust, on the pavement looking down the street
    q = _clear(sf, 934.6, 282.4, ("pavement",))
    if q:
        yield "furniture/bench", q[0], q[1], float(ground(q[0], q[1])) + .13, 180 + r.uniform(-6, 6), .95