"""Cell c19_30: the big retail park on бул. История Славянобългарска 21 (JYSK, Pepco,
Хиполенд, Via Trakia, Офис Експрес, "При Павката" and the others mapped inside) with its
mapped parking, plus the small transportation hut and the house at the rail spur.

The park box, the parked cars and the zebra crossing come from the shared modules. This
adds the street furniture the empty forecourt misses: steel street lamps along the
boulevard pavement (no light_pole points are mapped here), a bench and a bin either
side of the main entrance, a bike rack, and two park lamps standing in the parking
field itself."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads, Wall, cell_box

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# along the shop front (u metres along edge 0 from the SE corner, out = metres from the wall)
LAMPS = [(18, 1.9), (52, 1.9), (85, 1.9)]
BENCHES = [(63, 1.5), (79, 1.5)]
BINS = [(68.5, 1.0), (74.5, 1.0)]
BIKES = [(90, 1.5)]
# standing in the parking field, north-west of the box (u along edge 1)
PARK_LAMPS = [(40, 9.0), (66, 9.0)]
PARK_FURN = [(52, 4.0)]          # bench + bin by the store doors on the parking side


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def _guards(cid):
    bx = cell_box(cid).bounds
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in roads.drivable() if not r["tunnel"] and not r["bridge"]
                              and roads.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    return lane, hs


def _edge_pt(b, ei, u, out):
    """point u metres along edge ei, out metres outside the wall; also the outward angle"""
    R = b.ring
    w = Wall(R[ei], R[(ei + 1) % len(R)], b.z0, b.z1)
    x, y, _ = w.at(min(u, w.L - .2), 0, 0)
    return x + w.n[0] * out, y + w.n[1] * out, math.degrees(math.atan2(w.n[1], w.n[0]))


def build(cell, m, lod):
    pass                                   # the forecourt is all paved already


def place(cell):
    sf = surfaces(cell)
    lane, hs = _guards(cell)
    r = rng(cell, "place")
    b = D.by_id["w178969934"]
    bx = cell_box(cell).bounds

    def ok(x, y, no_lane=True):
        if not (bx[0] - 2 <= x <= bx[2] + 2 and bx[1] - 2 <= y <= bx[3] + 2):
            return False
        p = Point(x, y)
        if hs.contains(p):
            return False
        if no_lane and lane.contains(p):
            return False
        return _cls(sf, x, y) not in _BLOCK

    def z(x, y):
        return ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0)

    for u, out in LAMPS:
        x, y, ang = _edge_pt(b, 0, u, out)
        if ok(x, y):
            yield "lights/lamp_steel", x, y, z(x, y), ang, 1.0     # arm over the pavement, toward the road
    for u, out in BENCHES:
        x, y, _ = _edge_pt(b, 0, u, out)
        if ok(x, y):
            yield "furniture/bench_iron", x, y, z(x, y), r.uniform(0, 360), .95 + .1 * r.random()
    for u, out in BINS:
        x, y, _ = _edge_pt(b, 0, u, out)
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    for u, out in BIKES:
        x, y, _ = _edge_pt(b, 0, u, out)
        if ok(x, y):
            yield "furniture/bike_rack", x, y, z(x, y), r.uniform(0, 180), 1.0
    for u, out in PARK_LAMPS:
        x, y, _ = _edge_pt(b, 1, u, out)
        if ok(x, y, no_lane=False):
            yield "lights/lamp_park", x, y, z(x, y), r.uniform(0, 360), 1.0
    for u, out in PARK_FURN:
        x, y, _ = _edge_pt(b, 1, u, out)
        if ok(x, y, no_lane=False):
            yield "furniture/bench_iron", x, y, z(x, y), r.uniform(0, 360), 1.0
            yield "furniture/bin_steel", x + 1.6, y + .8, z(x + 1.6, y + .8), r.uniform(0, 360), 1.0