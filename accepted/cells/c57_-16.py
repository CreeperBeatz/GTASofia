"""c57_-16: the Kaufland retail park edge and the old "Стадион" warehouses.

The map carries the bus stops and the car park but none of the small street
furniture, so: bollard rows keeping cars off the plaza in front of the shops,
bins and bike racks at the entrances, a shared waste pad by the warehouse, and a
few concrete planters softening the long retail frontage.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, roads

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}
PAD_LN, PAD_WD = 5.4, 2.8


class Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self.box = cell_box(cell)
        near = self.box.buffer(30)
        self.hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                                     if b.poly().intersects(near)] or [shapely.Point(1e9, 1e9)])
        shapely.prepare(self.hs)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y):
        pt = Point(x, y)
        if not self.box.contains(pt): return False
        if self.hs.contains(pt): return False
        c = self.cls(x, y)
        if c in _BLOCK: return False
        return not roads.in_lane(x, y, .3)

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)

    def spot(self, x, y, tries=30):
        if self.ok(x, y): return x, y
        r = rng(x, y, "spot")
        for i in range(tries):
            a = r.uniform(0, 2 * math.pi)
            d = 1.0 + i * .45
            xx, yy = x + math.cos(a) * d, y + math.sin(a) * d
            if self.ok(xx, yy): return xx, yy
        return None


# bollard row between the car park and the plaza in front of Kaufland
BOLLARDS = [(9759 + (i % 2) * .3, -4757 + i * 4.6) for i in range(13)]
# and a short row guarding the market pavilion forecourt
BOLLARDS += [(9772 + i * 2.6, -4676.5) for i in range(5)]
# bins and racks at the entrances (kept clear of the Kaufland footprint)
BINS = [(9792, -4774), (9790, -4766), (9748, -4724), (9776, -4672)]
RACKS = [(9794, -4770), (9788, -4762), (9779, -4669)]
# shared waste pad by the warehouse "Стадион", on its east side
PAD = (9692, -4718)
PAD_ANG = 90.0
# concrete planters along the retail frontage
PLANTERS = [(9722, -4757), (9730, -4756), (9746, -4757), (9754, -4758)]


def place(cell):
    S = Site(cell)
    r = rng(cell, "c16")
    for bx, by in BOLLARDS:
        p = S.spot(bx, by)
        if p: yield "furniture/bollard", p[0], p[1], S.z(*p), 0.0, .9 + .2 * r.random()
    for bx, by in BINS:
        p = S.spot(bx, by)
        if p: yield "furniture/bin_steel", p[0], p[1], S.z(*p), r.uniform(0, 360), 1.0
    for bx, by in RACKS:
        p = S.spot(bx, by)
        if p: yield "furniture/bike_rack", p[0], p[1], S.z(*p), r.uniform(0, 180), 1.0
    p = S.spot(*PAD)
    if p:
        ang = pad_ang(S, p[0], p[1], PAD_ANG)
        if ang is not None:
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for i in range(2):
                xx, yy = p[0] + ca * 1.7 * i, p[1] + sa * 1.7 * i
                if S.ok(xx, yy):
                    yield "furniture/container", xx, yy, S.z(xx, yy), ang + rng(xx, yy, "ra").uniform(-4, 4), 1.0
            for i in range(2):
                u = rng(p[0], p[1], "bu%d" % i).uniform(-1, 2)
                v = rng(p[0], p[1], "bv%d" % i).uniform(.8, 1.2) * rng(p[0], p[1], "sg%d" % i).choice((-1, 1))
                xx, yy = p[0] + ca * u - sa * v, p[1] + sa * u + ca * v
                if S.ok(xx, yy): yield "furniture/trashbag", xx, yy, S.z(xx, yy), rng(xx, yy, "br").uniform(0, 360), rng(xx, yy, "bs").uniform(.85, 1.1)
    for px, py in PLANTERS:
        p = S.spot(px, py)
        if p: yield "furniture/block", p[0], p[1], S.z(*p), rng(p[0], p[1], "bl").uniform(0, 90), .8 + .3 * r.random()


def pad_corners(x, y, ang):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(x + ca * su * PAD_LN / 2 - sa * sv * PAD_WD / 2,
             y + sa * su * PAD_LN / 2 + ca * sv * PAD_WD / 2)
            for su in (-1, 1) for sv in (-1, 1)]


def pad_ang(S, x, y, base):
    for d in (0, 90, 45, -45, 30, -30, 60, -60, 20, -20):
        a = (base + d) % 180
        if all(S.ok(*q) for q in pad_corners(x, y, a)): return a
    return None


def build(cell, m, lod):
    if lod > 1: return
    S = Site(cell)
    p = S.spot(*PAD)
    if not p: return
    ang = pad_ang(S, p[0], p[1], PAD_ANG)
    if ang is None: return
    m.box("concrete", (p[0], p[1], S.z(*p) - .07), (PAD_LN, PAD_WD, .14), rot=ang)