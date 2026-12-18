"""Cell c31_10: the Maria Louiza bathhouse pools at the west edge, the round kiosk
and the public building at the east edge, and the forest path between them.  The map
gave one bench and one basket; the pools, the kiosk plaza and the path head get the
rest a park like this needs: benches round the deck looking at the water, a drinking
fountain by the bathhouse, benches and a bin on the kiosk plaza, an info board and a
lamp at the path head, a bench and lamps on the paved stretch through the trees, and
worn dirt along the dirt path."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, roads

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

BENCHES = [(4435, 432, 273), (4421, 437, 304), (4450, 419, 196),   # pool deck, at the water
           (4593, 471, 110), (4596, 485, 180),                     # kiosk plaza, at the kiosk
           (4546, 576, 300)]                                       # forest path, under the trees
BINS = [(4425, 442, 0), (4598, 458, 0)]
FOUNTAINS = [(4445, 423, 70)]                                      # by the bathhouse, facing it
BOARDS = [(4488, 563, 15)]                                         # path head, facing the walker
LAMPS = [(4489, 560), (4541, 581), (4581, 543)]                    # no lamp is mapped at all

# worn ground: (kind, geometry, material, dz)
RIBBONS = [([(4484, 562), (4520, 551), (4560, 538), (4600, 525)], 0.9, "soil", .03)]
WEAR = [(4486, 561, 2.0, "soil", .03), (4492, 594, 1.6, "soil", .03),
        (4526, 533, 2.5, "grass_dry", .03), (4550, 545, 2.0, "grass_dry", .03),
        (4510, 520, 2.0, "grass_dry", .03), (4460, 432, 1.8, "soil", .03)]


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
    for x, y, rot in FOUNTAINS:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/drinking_fountain", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
            rot + r.uniform(-4, 4), 1.0
    for x, y, rot in BOARDS:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/info_board", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
            rot + r.uniform(-4, 4), 1.0