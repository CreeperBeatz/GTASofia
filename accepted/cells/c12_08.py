"""Street-level detail for c12_08 (ж.к. Хиподрума, north of Кюстендил бул.): worn dirt paths
through the courtyards between the panel rows, two small children's corners the map marks
at (727,137) and (689,134) with a swing, a slide, a sand box and a bench each, and the two
fuel vending machines on the industrial plot at the south edge. Heights from ground();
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


def _sandbox(m, x, y, ang, w=2.2, d=1.6):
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

    # ---- worn paths through the courtyards
    _worn(m, sf, [(668, 141), (678, 149), (692, 148), (706, 148)], 1.1)     # between blk.105, blk.103 and blk.111
    _worn(m, sf, [(678, 149), (676, 136), (674, 124)], 1.0)                 # branch north towards blk.103
    _worn(m, sf, [(712, 158), (718, 148), (722, 140)], 1.0)                 # blk.111 corner to the east footway
    _worn(m, sf, [(727, 136), (722, 131)], 1.0)                             # children's corner to the footway
    _worn(m, sf, [(689, 133), (695, 129)], 1.0)

    # ---- children's corners: gravel pads under the equipment
    for (cx, cy) in ((727, 137), (689, 134)):
        q = _clear(sf, cx, cy, ("yard",))
        if not q: continue
        x, y = q
        pad = Point(x, y).buffer(2.8, resolution=8).intersection(sf.get("yard"))
        if pad is not None and not pad.is_empty:
            m.drape("gravel", pad, .08, 2, "#c9c2b4")
        _sandbox(m, x + 1.6, y - 1.5, 15 + (0 if cx == 727 else 120))

    # The two "vending:fuel" points (718,3) and (724,0) fall inside the warehouse w142268800
    # (its footprint crosses the cell border from c12_07) and every free spot around it is a
    # traffic lane, so they are left unmodelled rather than pushed into the road.


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")

    # swing and slide at the two marked children's corners, benches beside them
    q = _clear(sf, 727, 137, ("yard",))
    if q:
        yield "furniture/swing", q[0] - .9, q[1] + .7, float(ground(q[0], q[1])) + .06, 100 + r.uniform(-12, 12), 1.0
    q = _clear(sf, 689, 134, ("yard",))
    if q:
        yield "furniture/slide", q[0] - .6, q[1] + .8, float(ground(q[0], q[1])) + .06, 260 + r.uniform(-12, 12), 1.0
    q = _clear(sf, 685.5, 131.5, ("path_paved", "pavement", "yard"))
    if q:
        yield "furniture/bench", q[0], q[1], float(ground(q[0], q[1])) + .13, 90 + r.uniform(-8, 8), .95
    q = _clear(sf, 731.5, 133.5, ("yard", "path_paved", "pavement"))
    if q:
        yield "furniture/bench", q[0], q[1], float(ground(q[0], q[1])) + .06, 250 + r.uniform(-8, 8), .95