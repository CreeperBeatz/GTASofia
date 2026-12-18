"""Cell details c07_32 — the 3019-ta / 3007-ya junction corner: workshop halls,
warehouses with lots, the parking entrance with booth and barrier, shop blocks
on the west. Nothing residential; the ground story is asphalt, apron and worn dirt.

build(): worn dirt paths from the lots across to the sheds and the shops,
oil stains under the containers, a parking booth + barrier at the big lot's
entrance off w832517290.
place(): containers and bins by the sheds, a bench by the path, bollards at the
lot corners.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
WALK = ("grass", "industrial", "yard", "bare", "path_unpaved")

SOIL = "#b3aa9c"           # worn-earth tint over the soil texture
STAIN = "#948d81"          # oily apron stain
CONC = "#b0aca2"           # concrete booth
CONC_D = "#8f8b82"         # darker concrete (roof slab, plinth)
GLASS = "#39515a"
METAL = "#5a6068"
BAR_W = "#c8ccd0"
BAR_R = "#b04a40"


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
    """Irregular oily/dirt stain on the industrial aprons and parking."""
    rr = rng(seed); pts = []
    for i in range(10):
        a = 2 * math.pi * i / 10
        rad = r * rr.uniform(.6, 1.25)
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    apron = unary_union([g for c in ("industrial", "yard", "parking") for g in (S.sf.get(c),) if g is not None and not g.is_empty])
    g = shapely.intersection(Polygon(pts), shapely.intersection(apron, S.box))
    if not g.is_empty: m.drape("soil", g, dz, 2, color)


def _booth(m, x, y, rot):
    """Parking booth: concrete box, window band on the road side, flat roof —
    the shelter the barrier is bolted to."""
    z = float(ground(x, y))
    m.drape("concrete", _rect(x, y, 4.2, 3.4, rot), .05, 4, CONC_D)   # apron
    m.box("concrete", (x, y, z + 1.35), (2.3, 1.9, 2.7), rot, color=CONC)
    m.box("concrete", (x, y, z + 2.82), (2.7, 2.3, .14), rot, color=CONC_D)
    # window band on the front (local -y = road side): glass recessed between posts
    gx, gy = _loc(x, y, rot, 0, -.96)
    m.box("glass", (gx, gy, z + 1.55), (1.5, .06, 1.0), rot, color=GLASS)
    for u in (-.78, 0, .78):
        px, py = _loc(x, y, rot, u, -.96)
        m.box("metal_dark", (px, py, z + 1.5), (.1, .1, 2.3), rot, color=METAL)


def _barrier(m, x, y, rot, length=4.4):
    """Barrier gate: steel post, raised bar with red/white bands across the lane."""
    z = float(ground(x, y))
    m.box("metal_dark", (x, y, z + .55), (.22, .22, 1.1), rot, color=METAL)
    ex, ey = _loc(x, y, rot, length, 0)
    m.tube("metal", [(x, y, z + 1.0), (ex, ey, z + 1.35)], .06, 6, BAR_W)
    for t in (.15, .4, .65, .9):
        bx, by = _loc(x, y, rot, length * t, 0)
        m.tube("metal", [(bx, by, z + 1.0 + .35 * t), (bx, by, z + 1.0 + .35 * t + .02)], .08, 6,
               BAR_R if int(t * 20) % 2 else BAR_W)


PATHS = [
    # big lot -> across the lane -> 3019-ta pavement, then along to the sheds
    [(-316, 4858), (-311, 4863), (-308, 4868), (-306, 4874), (-308, 4880),
     (-318, 4882.5), (-328, 4885), (-333, 4885.3)],
    # north yard stub: from the oil stains down toward the road
    [(-345, 4950), (-350, 4945.5), (-353, 4941.5)],
    # small lot, north of w832517290: from the booth west along the lot
    [(-337, 4849.5), (-345, 4851), (-355, 4853), (-365, 4855), (-374, 4856)],
    # down to the warehouse's north face (crosses the lot road — worn paths do)
    [(-374, 4856), (-372, 4848), (-368, 4843), (-362, 4840)],
    # along the warehouse's east side into the big lot
    [(-352, 4836), (-350, 4830), (-349, 4824)],
]

STAINS = [(-378.2, 4829.2, 2.0, "s1"), (-345, 4950.5, 2.0, "s2"), (-331, 4885, 1.8, "s3")]

ITEMS = [  # name, x, y, rot
    ("furniture/container", -332, 4884.5, 78),
    ("furniture/container", -338, 4885.5, 78),
    ("furniture/container", -378.2, 4830.5, 14),
    ("furniture/container", -344.5, 4950, 70),
    ("furniture/container", -379.7, 4827.1, 74),
    ("furniture/container_green", -345.1, 4953.6, -13),
    ("furniture/container_green", -347.5, 4964.5, 74),
    ("furniture/trashbag", -331, 4883.3, 0),
    ("furniture/bench", -334.5, 4885.8, 76),
    ("furniture/bollard", -341, 4848, 0),
    ("furniture/bollard", -337, 4847.2, 0),
    ("furniture/bollard", -355, 4839.2, 0),
    ("furniture/bollard", -353, 4839.8, 0),
]


def build(cell, m, lod):
    S = _Site(cell)
    for pts in PATHS: _path(m, S, pts, step=4 if lod == 0 else 8)
    if lod == 0:
        for cx, cy, r, seed in STAINS: _stain(m, S, cx, cy, r, seed)
        _booth(m, -338, 4848.5, 5)
        _barrier(m, -340.5, 4849, 165)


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