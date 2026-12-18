"""c37_-8 - Darvenitsa South: the market corner by the old tent, the depot yard and
the bus-stop foreface on Свети Климент Охридски.

What the cell adds: a row of market stalls on the bare ground west of the retail
unit (the tent was a market hall, the stalls stay), a gravel apron under them,
worn paths from the bus stop up to the vending machine and a loop round the
sculpture, a transformer hut at the depot, entrance pads and the benches, bins,
bike racks and bollards the mapped points do not carry.
Standalone file: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads

# ---- small site helper (standalone copy of the furniture.py _Site idea) --------
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "parking": 0.0, "bare": 0.0}


class _Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self._lane = None

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                return k
        return None

    def open(self, x, y):
        return self.cls(x, y) not in _BLOCK

    def lane(self):
        if self._lane is None:
            bx = shapely.box(*cell_box(self.cell).bounds).buffer(30)
            self._lane = shapely.union_all(
                [roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                 for r in roads.drivable()
                 if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(bx)]
                or [shapely.Point(1e7, 1e7)])
        return self._lane

    def free(self, x, y):
        return self.open(x, y) and not shapely.contains(self.lane(), Point(x, y))

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)


def _rectpoly(x, y, w, d, rot=0.0):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    return Polygon([(x + ca * u - sa * v, y + sa * u + ca * v)
                    for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])


def worn_path(m, S, pts, width=2.4, dz=0.09, mat="soil"):
    poly = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    poly = poly.difference(S.lane().buffer(0.3))
    for k in ("building", "carriageway", "water", "cut", "tram_bed", "pitch",
              "playground", "parking", "pavement", "path_paved"):
        g = S.sf.get(k)
        if g is not None:
            poly = poly.difference(g)
    poly = poly.intersection(shapely.box(*cell_box(S.cell).bounds))
    for g in shapely.get_parts(poly):
        if g.geom_type == "Polygon" and g.area > 3:
            m.drape(mat, g, dz, 4.0)


def pad(m, S, x, y, w, d, rot=0.0):
    if not S.free(x, y):
        return
    poly = _rectpoly(x, y, w, d, rot)
    for k in ("carriageway", "water", "cut", "tram_bed", "building", "pavement", "path_paved"):
        g = S.sf.get(k)
        if g is not None:
            poly = poly.difference(g)
    for g in shapely.get_parts(poly):
        if g.geom_type == "Polygon" and g.area > 1.5:
            m.drape("concrete", g, 0.15, 3.0, color="#a49f94")


STALLS = [(5605, -3180, 0), (5605, -3187, 0), (5606, -3194, 0), (5626, -3175, 180)]
CANVAS = ["#8d4a3b", "#4d5a66", "#6d675b", "#7d7461"]      # faded red / blue / grey / olive


def stall(m, S, x, y, rot, r):
    """one market stall: four posts, sloped cloth canopy, trestle table, two crates"""
    z0 = float(ground(x, y))
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda u, v, z: (x + ca * u - sa * v, y + sa * u + ca * v, z0 + z)
    w, d, h = 3.0, 2.0, 2.25
    for u in (-w / 2 + .12, w / 2 - .12):
        for v in (-d / 2 + .12, d / 2 - .12):
            m.tube("metal_dark", [P(u, v, 0), P(u, v, h)], .035, 5, color="#4a4a48")
    col = CANVAS[r.randrange(len(CANVAS))]
    hr = h + .45
    m.quad("fabric", P(-w / 2, -d / 2, h), P(w / 2, -d / 2, h),
           P(w / 2, 0, hr), P(-w / 2, 0, hr), color=col)
    m.quad("fabric", P(-w / 2, 0, hr), P(w / 2, 0, hr),
           P(w / 2, d / 2, h), P(-w / 2, d / 2, h), color=col)
    for u0, u1, v0, v1 in ((-w / 2, w / 2, -d / 2, -d / 2), (w / 2, w / 2, -d / 2, d / 2),
                           (w / 2, -w / 2, d / 2, d / 2), (-w / 2, -w / 2, d / 2, -d / 2)):
        m.quad("fabric", P(u0, v0, h), P(u1, v1, h), P(u1, v1, h - .30), P(u0, v0, h - .30), color=col)
    m.box("wood", P(0, .25, .78), (w - .8, .8, .06), rot, color="#8a6a42")
    for u in (-w / 2 + .7, w / 2 - .7):
        m.box("wood", P(u, .25, .39), (.08, .7, .78), rot, color="#7d5f3b")
    m.box("plastic", P(-.7, .3, .95), (.5, .4, .3), rot, color="#5b6a52")
    m.box("plastic", P(.6, .2, .93), (.45, .38, .26), rot, color="#6a6258")


def hut(m, x, y, rot, r):
    """concrete transformer hut: box, roof slab, vent boxes, door"""
    z0 = float(ground(x, y))
    m.box("concrete", (x, y, z0 + 1.15), (2.6, 1.9, 2.3), rot, color="#9b968b")
    m.box("concrete", (x, y, z0 + 2.42), (2.8, 2.1, .14), rot, color="#8e897d")
    m.box("metal_dark", (x, y, z0 + 1.0), (1.0, .06, 1.9), rot, color="#4a4a48")     # door
    m.box("metal_dark", (x + .9, y, z0 + 2.0), (.7, .3, .5), rot, color="#6e6c66")   # vent
    m.box("metal", (x - .9, y, z0 + 2.0), (.5, .26, .4), rot, color="#7c7a74")       # meter box


PATHS = [
    [(5691, -3011), (5698, -3024), (5706, -3040), (5712, -3062)],   # bus stop -> vending
    [(5663, -3087), (5668, -3092), (5674, -3087), (5668, -3082), (5663, -3087)],  # sculpture loop
    [(5680, -3124), (5684, -3122), (5688, -3120)],                  # shop frontage
]
APRON = [(5606, -3176), (5606, -3186), (5608, -3196)]
HUTS = [(5694, -3086, 0), (5660, -3094, 20)]
PADS = [(5688, -3011, 3.0, 2.0, 0.0), (5670, -3090, 4.0, 3.0, 0.0)]


def build(cell, m, lod):
    if lod:
        return
    S = _Site(cell)
    r = rng(cell, "stall")
    taken = []
    for x, y, rot in STALLS:
        if not S.free(x, y):
            continue
        if any(math.hypot(x - tx, y - ty) < 3.5 for tx, ty in taken):
            continue
        taken.append((x, y))
        stall(m, S, x, y, rot, r)
    for pts in PATHS:
        worn_path(m, S, pts)
    worn_path(m, S, APRON, width=4.0, dz=0.09, mat="gravel")
    for x, y, rot in HUTS:
        if S.free(x, y):
            hut(m, x, y, rot, r)
    for x, y, w, d, rot in PADS:
        pad(m, S, x, y, w, d, rot)


BENCH = [(5689, -3010, 90), (5694, -3011, 90),          # bus stop
         (5666, -3088, 60), (5671, -3089, 120),         # sculpture plaza
         (5712, -3066, 0),                              # by the vending machine
         (5682, -3124, 180)]                            # shop frontage
BIN = [(5696, -3009), (5716, -3068), (5686, -3125), (5672, -3084), (5700, -3052)]
RACK = [(5716, -3126, 0), (5665, -3098, 0), (5684, -3014, 90)]
BOLL = [(5679, -3127, 0), (5682, -3127, 0), (5685, -3127, 0), (5688, -3127, 0)]


def place(cell):
    S = _Site(cell)
    yield "furniture/statue", 5669, -3092, S.z(5669, -3092), 225.0, 1.0   # mapped artwork spot, moved 2 m off the depot wall onto open ground
    for x, y, rot in BENCH:
        if S.free(x, y):
            yield "furniture/bench", x, y, S.z(x, y), rot, 1.0
    for x, y in BIN:
        if S.free(x, y):
            yield "furniture/bin_steel", x, y, S.z(x, y), 0.0, 1.0
    for x, y, rot in RACK:
        if S.free(x, y):
            yield "furniture/bike_rack", x, y, S.z(x, y), rot, 1.0
    for x, y, rot in BOLL:
        if S.free(x, y):
            yield "furniture/bollard", x, y, S.z(x, y), rot, 1.0
    if S.free(5715, -3069):
        yield "furniture/cabinet_s", 5715, -3069, S.z(5715, -3069), 180.0, 1.0