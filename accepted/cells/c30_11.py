"""Cell c30_11: the CSKA "Balgarska armiya" stadium in Borisova Gradina.  The stand
ring r18254616 wraps the pitch; a paved promenade runs inside the ring between the
stand and the pitch, with four gates on the stand side and the service road and the
two training pitches to the east.  The park side gets the things a city park has but
the map never mapped: park lamps on the promenade, benches and bins at the gates, a
bike rack by the middle gate, benches and a bin on the little plaza in front of the
kiosk-shop, and worn dirt at the gate thresholds and road mouths."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# park lamps: the ten mapped street_lamp points (the lights module only reads
# light_pole, so without these the whole complex stands dark) + two on the promenade
LAMPS = [(4341, 764), (4337, 782), (4349, 773), (4370, 796), (4204, 641),
         (4272, 707), (4290, 725), (4308, 754), (4305, 772), (4294, 785),
         (4210, 695), (4237, 724)]
# iron benches on the promenade, looking across at the pitch (the stand is behind them)
BENCHES = [(4213, 699, 135), (4231, 716, 130), (4241, 727, 140), (4257, 744, 135),
           (4335, 763, 315), (4347, 778, 247)]          # last two on the shop plaza
BINS = [(4224, 709, 0), (4249, 735, 0), (4327, 757, 0)]
BIKES = [(4234, 720, 45)]                               # by the middle gate

# worn ground: (x, y, radius, material, dz) - gate thresholds, road mouths, forest edge
WEAR = [(4216, 699, 1.6, "soil", .02), (4232, 716, 1.6, "soil", .02),
        (4247, 731, 1.5, "soil", .02), (4263, 748, 1.6, "soil", .02),
        (4320, 750, 2.2, "soil", .03),
        (4330, 772, 2.0, "grass_dry", .03), (4369, 634, 2.5, "grass_dry", .03)]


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
    for x, y, rot in BIKES:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p) or _cls(sf, x, y) in _BLOCK:
            continue
        yield "furniture/bike_rack", x, y, ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0), \
            rot + r.uniform(-8, 8), 1.0