"""c12_22: the fire-faculty campus (U-shape at 575-637, 2821-2868), the Ilinden tower, the
long narrow park to the east and the Holy Trinity church on its plaza. The campus court is
bare paved ground in the data and the park has no furniture at all - this file puts the
planters, benches, bins, racks and the drinking fountain where people actually use them."""
import math
from ks import ground, surfaces, rng
from ks import roads as R
from shapely.geometry import Point

# ---- sizes (m) ------------------------------------------------------------------
PLANTER = (1.3, 1.3, 0.55)     # the campus concrete planters
PAD_R = 1.4                    # paving pad under the park drinking fountain
PAD_DZ = 0.13

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


def _site(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and g.covers(pt): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and g.covers(pt): return k
        return None

    def ok(x, y):
        return cls(x, y) not in _BLOCK and not R.in_lane(x, y, .3)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)
    return cls, ok, z


def build(cell, m, lod):
    if lod > 1: return
    # ---- two concrete planters in the open part of the faculty court
    for x, y in ((617.0, 2862.0), (623.0, 2861.0)):
        z0 = float(ground(x, y))
        m.box("concrete", (x, y, z0 + PLANTER[2] / 2), PLANTER, color="#a5a196")
        m.box("soil", (x, y, z0 + PLANTER[2] + .01), (PLANTER[0] - .16, PLANTER[1] - .16, .05), color="#6a5a44")
    # ---- a paving pad under the drinking fountain in the park
    m.drape("paving", Point(740.0, 2825.0).buffer(PAD_R, quad_segs=8), PAD_DZ, 2.0, color="#c4c0b6")


def place(cell):
    cls, ok, z = _site(cell)
    r = rng(cell, "c12_22")

    # ---- the faculty court: benches, bike racks, a bin, shrubs in the planters
    for x, y, rot in ((621.0, 2865.0, 180), (608.0, 2866.0, 0)):
        if ok(x, y): yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    for x, y in ((622.0, 2864.0), (626.0, 2859.0)):
        if ok(x, y): yield "furniture/bike_rack", x, y, z(x, y), r.uniform(0, 180), 1.0
    if ok(630.0, 2862.0): yield "furniture/bin_steel", 630.0, 2862.0, z(630.0, 2862.0), 0.0, 1.0
    for x, y in ((617.0, 2862.0), (623.0, 2861.0)):            # shrubs in the planters
        yield "trees/shrub", x, y, float(ground(x, y)) + .62, r.uniform(0, 360), .5 + .15 * r.random()
    for x, y in ((606.0, 2868.0), (628.0, 2857.0), (616.0, 2856.0)):
        if ok(x, y): yield "trees/shrub", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), .7 + .4 * r.random()

    # ---- the park: three benches along it, the drinking fountain, a bin, shrubs
    for x, y, rot in ((730.0, 2812.0, 90), (745.0, 2830.0, 60), (755.0, 2845.0, 30)):
        if ok(x, y):
            yield ("furniture/bench_iron" if r.random() < .5 else "furniture/bench"), x, y, z(x, y), rot + r.uniform(-8, 8), 1.0
    if ok(740.0, 2825.0): yield "furniture/drinking_fountain", 740.0, 2825.0, float(ground(740.0, 2825.0)) + PAD_DZ, 200.0, 1.0
    if ok(748.0, 2833.0): yield "furniture/bin_steel", 748.0, 2833.0, z(748.0, 2833.0), 0.0, 1.0
    for x, y in ((735.0, 2818.0), (760.0, 2850.0), (725.0, 2825.0), (752.0, 2820.0)):
        if ok(x, y): yield "trees/shrub", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), .7 + .5 * r.random()

    # ---- the church plaza: two benches and a bin for the visitors
    for x, y, rot in ((770.0, 2968.0, 180), (766.0, 2969.5, 200)):
        if ok(x, y): yield "furniture/bench", x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    if ok(772.0, 2966.0): yield "furniture/bin_steel", 772.0, 2966.0, z(772.0, 2966.0), 0.0, 1.0
    for x, y in ((757.0, 2967.0), (760.0, 2970.5), (775.0, 2968.0)):
        if ok(x, y): yield "trees/shrub", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), .6 + .4 * r.random()