"""c57_-17: low-rise residential quarter (Владичина ливада / Цветна градина / Музейна).

Street-level life the map does not carry: waste-container pads by the block and
garage entrances, a bin or two where people actually drop bags, one bench in the
little park, and clothes-lines in the side yards between the sheds and houses.
"""
import math
import shapely
from shapely.geometry import Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, roads

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}
_ROADY = ("residential", "service", "tertiary", "unclassified")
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
        self._roads = None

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
        """the anchor if it stands, else a nearby valid spot, else None"""
        if self.ok(x, y): return x, y
        r = rng(x, y, "spot")
        for i in range(tries):
            a = r.uniform(0, 2 * math.pi)
            d = 1.0 + i * .45
            xx, yy = x + math.cos(a) * d, y + math.sin(a) * d
            if self.ok(xx, yy): return xx, yy
        return None

    def line_ok(self, pts):
        return all(self.ok(*q) for q in pts)

    @property
    def roads(self):
        if self._roads is None:
            self._roads = [(shapely.LineString(r["pts"]), r) for r in D.in_cell("roads", self.cell)
                           if r["kind"] in _ROADY and len(r["pts"]) > 1]
        return self._roads

    def road_angle(self, x, y):
        bd, ang = 1e18, 0.0
        for g, r in self.roads:
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd:
                loc = shapely.line_locate_point(g, q)
                q2 = shapely.line_interpolate_point(g, min(loc + 2, g.length))
                bd, ang = d, math.degrees(math.atan2(q2.y - q.y, q2.x - q.x))
        return ang


def pad_corners(x, y, ang):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(x + ca * su * PAD_LN / 2 - sa * sv * PAD_WD / 2,
             y + sa * su * PAD_LN / 2 + ca * sv * PAD_WD / 2)
            for su in (-1, 1) for sv in (-1, 1)]


def pad_ang(S, x, y, base):
    """first angle (of a few tried) whose whole slab stands clear of buildings, lanes and plots"""
    for d in (0, 90, 45, -45, 30, -30, 60, -60, 20, -20):
        a = (base + d) % 180
        if S.line_ok(pad_corners(x, y, a)): return a
    return None


# container pads by the entrances of the 3-floor blocks and the garage rows
CONTAINERS = [(9617, -4992), (9684, -4994), (9747, -4985), (9734, -4952),
              (9775, -4861), (9795, -4810), (9670, -4969), (9752, -4851)]
BINS = [(9612, -4991), (9730, -4950), (9771, -4859), (9794, -4808)]
# side yards for the clothes-lines: sheds and small houses, away from the roads
LINES = [(9703, -4993), (9723, -4973), (9718, -4954), (9687, -4920),
         (9740, -4874), (9741, -4859), (9778, -4939)]
PARK_BENCH, PARK_BIN = (9694, -4845), (9696.5, -4843)


def place(cell):
    S = Site(cell)
    for ax, ay in CONTAINERS:
        p = S.spot(ax, ay)
        if not p: continue
        x, y = p
        ang = pad_ang(S, x, y, S.road_angle(x, y))
        if ang is None: continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        n = 2 if rng(x, y, "cn").random() < .6 else 1
        for i in range(n):
            xx, yy = x + ca * 1.7 * i, y + sa * 1.7 * i
            if not S.ok(xx, yy): continue
            nm = "container_green" if rng(xx, yy, "cg").random() < .3 else "container"
            yield "furniture/" + nm, xx, yy, S.z(xx, yy), ang + rng(xx, yy, "cr").uniform(-4, 4), 1.0
        for i in range(rng(x, y, "cb").choice((0, 1, 1, 2))):      # bags that did not fit
            u = rng(x, y, "bu%d" % i).uniform(-1, 2)
            v = rng(x, y, "bv%d" % i).choice((-1, 1)) * rng(x, y, "bw%d" % i).uniform(.8, 1.1)
            xx, yy = x + ca * u - sa * v, y + sa * u + ca * v
            if S.ok(xx, yy):
                yield "furniture/trashbag", xx, yy, S.z(xx, yy), rng(xx, yy, "br").uniform(0, 360), rng(xx, yy, "bs").uniform(.85, 1.1)
    for bx, by in BINS:
        p = S.spot(bx, by)
        if p: yield "furniture/bin_steel", p[0], p[1], S.z(*p), rng(p[0], p[1], "bi").uniform(0, 360), 1.0
    p = S.spot(*PARK_BENCH)
    if p: yield "furniture/bench_iron", p[0], p[1], S.z(*p), math.degrees(math.atan2(PARK_BIN[1] - p[1], PARK_BIN[0] - p[0])) + 180, 1.0
    p = S.spot(*PARK_BIN)
    if p: yield "furniture/bin_steel", p[0], p[1], S.z(*p), 0.0, 1.0


def _clothesline(m, x, y, z, ang, half=2.2):
    """two steel poles and two sagging wires across the yard"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    h = 2.3
    for s in (-half, half):
        m.box("metal", (x + ca * s, y + sa * s, z + h / 2), (.07, .07, h))
    for wz in (2.05, 1.72):
        p0 = (x - ca * half, y - sa * half, z + wz)
        p1 = (x + ca * half, y + sa * half, z + wz)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2 - .06)
        m.tube("metal", [p0, mid], .006, sides=4, caps=False)
        m.tube("metal", [mid, p1], .006, sides=4, caps=False)


def build(cell, m, lod):
    if lod > 1: return
    S = Site(cell)
    for ax, ay in CONTAINERS:
        p = S.spot(ax, ay)
        if not p: continue
        x, y = p
        ang = pad_ang(S, x, y, S.road_angle(x, y))
        if ang is None: continue
        z = S.z(x, y)
        m.box("concrete", (x, y, z - .07), (PAD_LN, PAD_WD, .14), rot=ang)
    if lod == 0:
        for lx, ly in LINES:
            lp = S.spot(lx, ly)
            if not lp: continue
            a0 = rng(lp[0], lp[1], "cla").uniform(0, 180)
            for d in (0, 45, 90, 135):
                la = (a0 + d) % 180
                lca, lsa = math.cos(math.radians(la)), math.sin(math.radians(la))
                if not S.line_ok([(lp[0] + lca * s, lp[1] + lsa * s) for s in (-2.2, -1.1, 0, 1.1, 2.2)]): continue
                _clothesline(m, lp[0], lp[1], S.z(*lp), la)
                break