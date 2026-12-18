"""Cell details c06_32 — the 3019-та corridor: warehouses, a retail strip, an 8-floor
factory-admin office. Nothing here is residential; the ground story is yard, apron and
worn dirt.

build(): worn soil paths from the roads to the shop front and the warehouse doors,
a roadside substation kiosk, oil/dirt stains on the industrial aprons.
place(): benches, bins, bollards and containers along the retail strip (w166922762)
and by the big warehouse (w166921309).
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
WALK = ("grass", "industrial", "yard", "bare", "path_unpaved")

SOIL = "#b3aa9c"           # worn-earth tint over the soil texture (vertex colour darkens)
STAIN = "#948d81"          # oily apron stain
CONC = "#b0aca2"           # concrete kiosk
CONC_D = "#8f8b82"         # darker concrete (roof slab, plinth)
DOOR = "#5d6a63"           # dull green-grey steel door
LOUVER = "#6a6e70"


class _Site:
    """surface lookup for one cell: where may things stand"""
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.box = cell_box(cell)
        self.blds = [(b["id"], Polygon(b["ring"], b["holes"])) for b in D.buildings
                     if shapely.intersects(self.box, Polygon(b["ring"]))]

    def cls(self, x, y):
        p = Point(x, y)
        for k in BLOCK:
            g = self.sf.get(k)
            if g is not None and not g.is_empty and shapely.covers(g, p): return k
        for k, g in self.sf.items():
            if k not in BLOCK and g is not None and not g.is_empty and shapely.covers(g, p): return k
        return None

    def ok(self, x, y):
        p = Point(x, y)
        if not self.box.contains(p): return False
        if self.cls(x, y) in BLOCK: return False
        return not any(g.covers(p) for _, g in self.blds)

    def z(self, x, y):
        return float(ground(x, y)) + (.13 if (self.cls(x, y) or "") in ("pavement", "path_paved", "cycleway") else 0.0)

    def walkable(self):
        return unary_union([g for g in (self.sf.get(c) for c in WALK) if g is not None and not g.is_empty])


def _rect(x, y, sx, sy, rot):
    r = math.radians(rot); C, S = math.cos(r), math.sin(r)
    return Polygon([(x + u * C - v * S, y + u * S + v * C) for u, v in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))])


def _loc(x, y, rot, u, v):
    r = math.radians(rot); C, S = math.cos(r), math.sin(r)
    return (x + u * C - v * S, y + u * S + v * C)


def _path(m, S, pts, width=2.0, dz=.07, color=SOIL, step=4):
    """Worn dirt path: a thin soil drape, clipped to the walkable surfaces so it
    never lies on the asphalt or inside a building."""
    g = shapely.intersection(LineString(pts).buffer(width / 2, cap_style=1), shapely.intersection(S.walkable(), S.box))
    if not g.is_empty: m.drape("soil", g, dz, step, color)


def _stain(m, S, cx, cy, r, seed, dz=.055, color=STAIN):
    """Irregular oily/dirt stain on the industrial aprons."""
    rr = rng(seed); pts = []
    for i in range(10):
        a = 2 * math.pi * i / 10
        rad = r * rr.uniform(.6, 1.25)
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    g = shapely.intersection(Polygon(pts), shapely.intersection(S.sf.get("industrial") or Polygon(), S.box))
    if not g.is_empty: m.drape("soil", g, dz, 2, color)


def _substation(m, x, y, rot):
    """Roadside transformer kiosk: concrete box, overhanging flat roof, steel door,
    louvered vents, gravel-concrete apron."""
    z = float(ground(x, y))
    m.drape("concrete", _rect(x, y, 4.6, 3.6, rot), .05, 4, CONC_D)
    m.box("concrete", (x, y, z + 1.35), (3.6, 2.6, 2.8), rot, color=CONC)
    m.box("concrete", (x, y, z + 2.81), (3.9, 2.9, .14), rot, color=CONC_D)
    dx, dy = _loc(x, y, rot, 0, -1.33)
    m.box("door", (dx, dy, z + 1.0), (.95, .07, 2.0), rot, color=DOOR)
    for u, v in ((1.83, .45), (1.83, -.55)):
        lx, ly = _loc(x, y, rot, u, v)
        m.box("metal_dark", (lx, ly, z + 1.95), (.07, .85, .55), rot, color=LOUVER)
    mx, my = _loc(x, y, rot, .38, -1.38)
    m.box("metal", (mx, my, z + 1.05), (.06, .06, .18), rot, color="#43474a")


PATHS = [
    [(-481, 4897.5), (-487, 4905), (-494, 4914), (-500, 4923), (-505.8, 4931.8)],   # 3019-та -> w363233626
    [(-502.7, 4992), (-488.2, 4988), (-473.8, 4984), (-460, 4980.3)],                # along the retail front
    [(-556, 4906), (-557, 4897), (-558, 4888), (-560, 4880), (-566, 4876), (-575, 4874.2)],  # road -> w166921309
    [(-514, 4903.5), (-500, 4901.5), (-488, 4899.5), (-476, 4898.5), (-466, 4898)],  # junction -> office south face
    [(-570, 4911), (-572.3, 4906)],                                                  # kiosk m1942624902
    [(-466, 4898), (-461.5, 4902.5), (-458.5, 4907), (-457.6, 4910.6)],              # branch -> w363233627
]
STAINS = [(-556.5, 4885, 2.5, "st1"), (-459, 4909.5, 2.0, "st2"), (-470, 4904, 1.8, "st3")]

ITEMS = [  # name, x, y, rot
    ("furniture/bench", -464.5, 4982.0, 75),
    ("furniture/bench", -490.3, 4989.4, 75),
    ("furniture/bin_steel", -484.8, 4987.7, 0),
    ("furniture/bin_steel", -496.3, 4990.7, 0),
    ("furniture/bin_steel", -570.5, 4906.5, 0),
    ("furniture/container", -593.9, 4878.6, -14),
    ("furniture/container", -580.9, 4875.3, -14),
    ("furniture/container_green", -495.3, 4960.8, -15),
    ("furniture/container_green", -506.2, 4931.3, -13),
    ("furniture/bollard", -467.4, 4982.8, 0),
    ("furniture/bollard", -476.1, 4985.2, 0),
    ("furniture/bollard", -493.4, 4989.9, 0),
    ("furniture/bollard", -502.1, 4992.3, 0),
    ("furniture/hydrant", -497.5, 4917.0, 0),
    ("furniture/cabinet", -445.0, 4937.5, 0),
    ("furniture/trashbag", -577.5, 4874.8, 0),
    ("furniture/bike_rack", -458.2, 4980.5, 75),
]


def build(cell, m, lod):
    S = _Site(cell)
    for pts in PATHS: _path(m, S, pts, step=4 if lod == 0 else 8)
    if lod == 0:
        for cx, cy, r, seed in STAINS: _stain(m, S, cx, cy, r, seed)
        _substation(m, -455, 4957, 12)


def place(cell):
    S = _Site(cell)
    for name, x, y, rot in ITEMS:
        if not S.ok(x, y): continue
        if R.in_lane(x, y, .3):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        k = name.split("/")[-1]
        if R.prop_blocks_lane(name, x, y, rot, 1): continue
        sc = .95 + .1 * rng(cell, name, round(x), round(y)).random()
        yield name, x, y, S.z(x, y), rot, sc