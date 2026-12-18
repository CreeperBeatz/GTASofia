"""c53_-9: offices and the hotel behind the wood-grove park on the slope.
The grove itself comes from the tree points and the mapped unpaved path; this
cell file adds what makes it a place to sit: two worn footpaths continuing into
the grove (the terrain drops ~15 m there, so every height comes from ground()),
benches and bins on the path, picnic tables in the clearings, two park lamps,
shrubs along the grove edge and bollards keeping cars off the hotel front."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

PATH_W = 1.5
SOIL_T = "#cfc6b2"
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "flowerbed": .06, "parking": .0, "carriageway": .0, "tram_bed": .0,
       "industrial": .0, "bare": .0, "water": -.6}
_STAND = ("pavement", "path_paved", "grass", "yard", "wood", "bare", "flowerbed", "path_unpaved")


class _Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k, g in self.sf.items():
            if g is not None and shapely.covers(g, pt): return k
        return None

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)


def _subpaths(pts, step=.7):
    dense = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        for i in range(n):
            t = i / n
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    dense.append(tuple(pts[-1]))
    out, cur = [], []
    for p in dense:
        if roads.in_lane(p[0], p[1], .0):
            if len(cur) > 1: out.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1: out.append(cur)
    return out


def _worn(m, pts, w=PATH_W, lift=.10):
    for seg in _subpaths(pts):
        m.ribbon("soil", seg, w, lambda xs, ys: ground(xs, ys) + lift, color=SOIL_T)


# ------------------------------------------------------------------ geometry
def build(cell, m, lod):
    if cell != "c53_-9": return

    # worn paths continuing from the mapped grove path into the wood
    _worn(m, [(8930.0, -3271.0), (8938.0, -3262.0), (8947.0, -3256.0)])
    _worn(m, [(8948.0, -3287.0), (8955.0, -3277.0), (8963.0, -3268.0), (8972.0, -3260.0)])
    # and a short one from the hotel side up to the grove mouth
    _worn(m, [(8912.0, -3288.0), (8918.0, -3283.0), (8924.0, -3276.0)], w=1.3)


# ------------------------------------------------------------------ props
def place(cell):
    if cell != "c53_-9": return iter(())
    S = _Site(cell)
    r = rng(cell, "props")
    out = []

    def add(name, x, y, rot=0.0, k=1.0):
        if S.cls(x, y) not in _STAND: return
        if roads.in_lane(x, y, .25):
            q = roads.push_out(x, y, .5)
            if q is None or math.dist(q, (x, y)) > 4: return
            x, y = q
        out.append((name, x, y, S.z(x, y), rot, k))

    # benches facing the grove paths, bins within a few steps
    add("furniture/bench", 8934.5, -3266.5, 120.0)
    add("furniture/bin_steel", 8936.3, -3265.0)
    add("furniture/bench", 8957.0, -3272.5, 65.0)
    add("furniture/bin_steel", 8958.6, -3270.8)
    add("furniture/bench_iron", 8966.0, -3262.0, 30.0)
    # picnic tables in the clearings
    add("furniture/picnic_table", 8943.0, -3258.5, 15.0 + r.uniform(-8, 8))
    add("furniture/picnic_table", 8980.0, -3252.0, 70.0 + r.uniform(-8, 8))
    # park lamps along the new paths
    add("lights/lamp_park", 8939.0, -3264.0)
    add("lights/lamp_park", 8961.0, -3275.0)
    # bollards in front of the hotel and along the paved strip
    for x, y in ((8866.0, -3237.5), (8872.0, -3237.0), (8878.0, -3236.5), (8902.0, -3236.0)):
        add("furniture/bollard", x, y)
    add("furniture/bike_rack", 8861.0, -3238.0, 90.0)
    # shrubs stitching the grove edge together
    for x, y in ((8918.0, -3290.0), (8925.0, -3283.0), (8915.0, -3277.0), (8933.0, -3275.0), (8949.0, -3291.0), (8927.0, -3268.0)):
        add("trees/shrub_b", x, y, r.uniform(0, 360), r.uniform(.85, 1.2))

    return iter(out)