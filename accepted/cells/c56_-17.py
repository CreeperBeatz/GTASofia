"""c56_-17: the green field with the five footpaths and the three small 1970s blocks
(ж.к. Експериментален бл. 16/17/37). Nothing is mapped here but the paths and the
trees, so the life comes from what a Sofia park actually has: benches and bins
where the paths run, one shared waste pad by the blocks, a picnic table at the
path junction and a small playground at the end of the long path by the blocks.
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

    def paths(self):
        return [(shapely.LineString(r["pts"]), r) for r in D.in_cell("roads", self.cell)
                if r["kind"] == "path" and len(r["pts"]) > 1]

    @staticmethod
    def beside(g, t, off):
        """point `off` metres to the left of the path at fraction t, plus the look angle"""
        loc = shapely.line_locate_point(g, g.interpolate(t, normalized=True))
        p = g.interpolate(loc)
        p2 = g.interpolate(min(loc + 1.0, g.length))
        dx, dy = p2.x - p.x, p2.y - p.y
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        return p.x + nx * off, p.y + ny * off, math.degrees(math.atan2(-ny, -nx))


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


# shared waste pad by the two blocks at the north-west corner
PAD = (9412.5, -4808.0)
PAD_ANG = 20.0
# picnic table at the junction of the four paths in the middle of the field
PICNIC = (9536.0, -4956.0)
# small playground at the end of the long path, on the grass by the blocks
PLAY = [(9424, -4824), (9428.5, -4821.5), (9421, -4828)]


def place(cell):
    S = Site(cell)
    paths = S.paths()
    r = rng(cell, "park")
    # benches and bins along the two long paths, spread and slightly jittered
    for g, road in paths:
        if g.length < 80: continue
        for t in (.3, .55, .8):
            side = 1 if r.random() < .5 else -1
            x, y, look = S.beside(g, t + r.uniform(-.03, .03), side * r.uniform(1.3, 1.9))
            p = S.spot(x, y)
            if not p: continue
            yield "furniture/bench_iron" if r.random() < .7 else "furniture/bench", p[0], p[1], S.z(*p), look + r.uniform(-6, 6), .92 + .16 * r.random()
        for t in (.42, .88):
            side = 1 if r.random() < .5 else -1
            x, y, _ = S.beside(g, t, side * r.uniform(.9, 1.3))
            p = S.spot(x, y)
            if p: yield "furniture/bin_steel", p[0], p[1], S.z(*p), r.uniform(0, 360), 1.0
    # short paths get one bin near the field
    for g, road in paths:
        if g.length >= 80: continue
        x, y, _ = S.beside(g, .6, 1.1)
        p = S.spot(x, y)
        if p: yield "furniture/bin_steel", p[0], p[1], S.z(*p), r.uniform(0, 360), 1.0
    # the block corner: waste pad, a bench and a bin facing the entrances
    p = S.spot(*PAD)
    if p:
        ang = pad_ang(S, p[0], p[1], PAD_ANG)
        if ang is not None:
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for i in range(2):
                xx, yy = p[0] + ca * 1.7 * i, p[1] + sa * 1.7 * i
                if S.ok(xx, yy):
                    yield "furniture/container_green" if i == 0 else "furniture/container", xx, yy, S.z(xx, yy), ang + rng(xx, yy, "ra").uniform(-4, 4), 1.0
            for i in range(2):
                xx, yy = p[0] + rng(p[0], p[1], "bu%d" % i).uniform(-1.5, 1.5), p[1] + rng(p[0], p[1], "bv%d" % i).uniform(-1.5, 1.5)
                if S.ok(xx, yy): yield "furniture/trashbag", xx, yy, S.z(xx, yy), rng(xx, yy, "br").uniform(0, 360), rng(xx, yy, "bs").uniform(.85, 1.1)
    for bx, by, is_bench in ((9409.5, -4806.0, True), (9509, -4801, False), (9511.5, -4799.5, False)):
        p = S.spot(bx, by)
        if not p: continue
        if is_bench:
            yield "furniture/bench_iron", p[0], p[1], S.z(*p), math.degrees(math.atan2(-4812 - p[1], 9404 - p[0])), 1.0
        else:
            yield "furniture/bin_steel", p[0], p[1], S.z(*p), r.uniform(0, 360), 1.0
    # picnic table and its bench at the path junction
    p = S.spot(*PICNIC)
    if p:
        yield "furniture/picnic_table", p[0], p[1], S.z(*p), rng(p[0], p[1], "pi").uniform(0, 180), 1.0
        p2 = S.spot(p[0] + 1.6, p[1] + .4)
        if p2: yield "furniture/bench", p2[0], p2[1], S.z(*p2), math.degrees(math.atan2(p[1] - p2[1], p[0] - p2[0])), 1.0
    # playground on the grass by the end of the long path
    for (px, py), nm in zip(PLAY, ("slide", "swing", "climbing_frame")):
        p = S.spot(px, py)
        if p: yield "furniture/" + nm, p[0], p[1], S.z(*p), rng(p[0], p[1], "pr").uniform(0, 360), 1.0


def build(cell, m, lod):
    if lod > 1: return
    S = Site(cell)
    p = S.spot(*PAD)
    if not p: return
    ang = pad_ang(S, p[0], p[1], PAD_ANG)
    if ang is None: return
    m.box("concrete", (p[0], p[1], S.z(*p) - .07), (PAD_LN, PAD_WD, .14), rot=ang)