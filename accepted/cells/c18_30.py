"""Cell c18_30: the railway-transport school and its paved yard, the voestalpine hall on
the бул. Илиянци service road, and the old workshop sheds south of the school.

The map gives the buildings and the trees; this adds what a working school yard and a
factory frontage keep: worn dirt at the door corners and along the footway between the
shed doors, benches and bins in the yard between the two school wings, a notice board
at the yard gate corner, bike racks by the east wing, a line of bollards in front of
the voestalpine hall (the mapped service road has no kerb furniture) and a waste
container by the hall's north corner."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, roads, Wall, cell_box

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# yard furniture of the school (paved yard between and around the two wings)
BENCHES = [(1928.6, 4520.6, 215), (1921.0, 4530.2, 205), (1958.6, 4473.4, 320)]
BINS = [(1930.4, 4518.6, 0), (1957.2, 4476.4, 0)]
BOARDS = [(1879.6, 4524.6, 300)]          # at the yard corner by the service road
BIKES = [(1956.0, 4479.5, 20), (1957.5, 4481.0, 20)]
# worn ground: door corners and the footway between the shed doors
WEAR = [(1878.5, 4523.0, 2.0), (1921.5, 4529.5, 2.4), (1929.0, 4519.5, 2.4),
        (1957.0, 4474.5, 2.0), (1950.0, 4430.0, 2.6), (1931.0, 4452.0, 2.4),
        (1968.0, 4452.0, 2.4), (1873.0, 4470.0, 2.2)]
RIBBONS = [([(1867.0, 4516.0), (1874.0, 4520.5), (1879.5, 4523.5)], 1.0, .02)]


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
    bx = cell_box(cid).bounds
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
    for pts, w, dz in RIBBONS:
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
        m.drape("soil", g, dz, step)
    for x, y, rad in WEAR:
        pts = [(x + rad * (1 + .25 * r.uniform(-1, 1)) * math.cos(a),
                y + rad * (1 + .25 * r.uniform(-1, 1)) * math.sin(a))
               for a in [2 * math.pi * k / 9 for k in range(9)]]
        m.drape("soil", Polygon(pts), .02, step)


def place(cell):
    sf = surfaces(cell)
    lane, hs = _guards(cell)
    r = rng(cell, "place")

    def ok(x, y, no_lane=True):
        p = Point(x, y)
        if hs.contains(p):
            return False
        if no_lane and lane.contains(p):
            return False
        return _cls(sf, x, y) not in _BLOCK

    for x, y, rot in BENCHES:
        if ok(x, y):
            yield "furniture/bench_iron", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
                rot + r.uniform(-6, 6), .95 + .1 * r.random()
    for x, y, rot in BINS:
        if ok(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
                rot + r.uniform(-30, 30), 1.0
    for x, y, rot in BOARDS:
        if ok(x, y):
            yield "furniture/info_board", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
                rot + r.uniform(-5, 5), 1.0
    for x, y, rot in BIKES:
        if ok(x, y):
            yield "furniture/bike_rack", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
                rot + r.uniform(-8, 8), 1.0

    # bollards along the voestalpine hall frontage on the service road (edge 0)
    b = D.by_id["w1279123181"]
    w = Wall(b.ring[0], b.ring[1], b.z0, b.z1)
    for u in (4, 9.5, 15, 20.5, 26):
        x, y, _ = w.at(u, 0, 0)
        x += w.n[0] * 1.7; y += w.n[1] * 1.7
        if not (cell_box(cell).bounds[0] <= x <= cell_box(cell).bounds[2] + 2
                and cell_box(cell).bounds[1] <= y <= cell_box(cell).bounds[3] + 2):
            continue
        if not ok(x, y):
            continue
        yield "furniture/bollard", x, y, ground(x, y) + .02, r.uniform(0, 90), 1.0
    # waste container at the north corner of the hall
    x, y = 1963.5, 4577.5
    if ok(x, y):
        yield "furniture/container_green", x, y, ground(x, y), 38 + r.uniform(-4, 4), 1.0