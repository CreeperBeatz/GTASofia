"""Cell c31_11: the picnic glade under the spruces at the east edge, the "Maymunnika"
gate at the west and the footway network between.  The map gave the tables, benches,
the sculpture and the water point; this adds what a working city park keeps around
them: lamps (three mapped street_lamp points plus one over the glade), a bin by the
tables and by the gate, an info board and a bike rack at the gate, benches on the
plaza by the sculpture and on the two unpaved paths, and worn dirt along the picnic
path and at the gate."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, roads

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

LAMPS = [(4586, 774), (4563, 798), (4566, 658), (4577, 622)]   # mapped + one over the glade
BENCHES = [(4585, 662, 330), (4581, 668, 330),                 # plaza, looking at the sculpture
           (4512, 662, 0), (4529, 750, 270)]                   # on the two unpaved paths
BINS = [(4433, 683, 0), (4566, 626, 0)]
BOARDS = [(4417, 684, 175)]                                    # at the gate, facing the walker
BIKES = [(4426, 689, 0)]

RIBBONS = [([(4500, 662), (4540, 652), (4588, 639)], 0.8, "soil", .03)]   # the picnic path
WEAR = [(4569, 627, 2.5, "soil", .02),          # scuffed ground under the tables
        (4418, 684, 1.5, "soil", .02), (4425, 687, 1.2, "soil", .02),     # gate approach
        (4528, 748, 2.0, "grass_dry", .03)]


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
    """the lane and building polygons exactly as ks check --cell builds them"""
    bx = D.cells[cid]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in roads.drivable() if not r["tunnel"] and not r["bridge"]
                              and roads.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    return lane, hs


def build(cell, m, lod):
    r = rng(cell, "wear")
    step = 2 if lod == 0 else 3
    for pts, w, mat, dz in RIBBONS:
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
        m.drape(mat, g, dz, step)
    for x, y, rad, mat, dz in WEAR:
        pts = [(x + rad * (1 + .25 * r.uniform(-1, 1)) * math.cos(a),
                y + rad * (1 + .25 * r.uniform(-1, 1)) * math.sin(a))
               for a in [2 * math.pi * k / 9 for k in range(9)]]
        m.drape(mat, shapely.Polygon(pts), dz, step)


def place(cell):
    sf = surfaces(cell)
    lane, hs = _guards(cell)
    r = rng(cell, "place")
    for x, y in LAMPS:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p):
            continue
        yield "lights/lamp_park", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), 0.0, 1.0
    for x, y, rot in BENCHES:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/bench_iron", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
            rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()
    for x, y, rot in BINS:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/bin_steel", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
            rot + r.uniform(-30, 30), 1.0
    for x, y, rot in BOARDS:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/info_board", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
            rot + r.uniform(-4, 4), 1.0
    for x, y, rot in BIKES:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/bike_rack", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
            rot + r.uniform(-8, 8), 1.0