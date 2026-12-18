"""Cell details c06_33 — the south-east fringe: long warehouses, the transport
shed (w363233643), a retail corner by Mickiewicz, a house cluster with gardens
and the plain grass the neighbours use as a park.

build(): a worn dirt loop around the park grass (roads clip it), worn paths to
the shop front and along the warehouse lane, oil stains by the sheds, wire
garden fences, clotheslines, garden beds.
place(): park benches, bins, a picnic table, containers by the sheds.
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
WOOD = "#7a6a52"
WIRE = "#5a5e60"
CLOTH = ("#8d99a6", "#c9c2b2", "#b9b6ad", "#7d8a94")   # faded, never new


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

    def on(self, kinds):
        return unary_union([g for c in kinds for g in (self.sf.get(c),) if g is not None and not g.is_empty])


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


def _loop(m, S, cx, cy, rx, ry, width=2.2, dz=.05, color=SOIL):
    """The park's worn dirt loop: an ellipse band, clipped to the grass so the
    crossing road stays clean."""
    pts = [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in
           [2 * math.pi * i / 48 for i in range(48)]]
    g = shapely.intersection(LineString(pts + [pts[0]]).buffer(width / 2, cap_style=1),
                             shapely.intersection(S.sf.get("grass") or Polygon(), S.box))
    if not g.is_empty: m.drape("soil", g, dz, 3, color)


def _stain(m, S, cx, cy, r, seed, dz=.055, color=STAIN):
    """Irregular oily/dirt stain on the industrial aprons."""
    rr = rng(seed); pts = []
    for i in range(10):
        a = 2 * math.pi * i / 10
        rad = r * rr.uniform(.6, 1.25)
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    g = shapely.intersection(Polygon(pts), shapely.intersection(S.on(("industrial", "yard")), S.box))
    if not g.is_empty: m.drape("soil", g, dz, 2, color)


def _clothesline(m, a, b, n_cloths, seed):
    """Two wooden posts and a sagging wire with faded cloths on it."""
    rr = rng(seed)
    za, zb = float(ground(*a)), float(ground(*b))
    for (px, py), pz in ((a, za), (b, zb)):
        m.tube("wood", [(px, py, pz - .1), (px, py, pz + 1.85)], .055, 6, WOOD)
    # the wire: 7 points, sagging in the middle
    pts = []
    for i in range(7):
        t = i / 6
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.78 - .22 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal", pts, .012, 4, WIRE)
    # cloths: single quads (fabric is double-sided), hanging from the wire
    for i in range(n_cloths):
        t0 = .18 + .62 * i / max(1, n_cloths - 1) if n_cloths > 1 else .4
        w = .55 + .3 * rr.random()
        h = .8 + .5 * rr.random()
        col = CLOTH[int(rr.random() * len(CLOTH))]
        quad = []
        for t in (t0, t0 + w):
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + 1.78 - .22 * math.sin(math.pi * t)
            quad.append((x, y, z))
        sway = .06 * (rr.random() - .5)
        m.quad("fabric", quad[0],
               (quad[1][0] + sway, quad[1][1] + sway, quad[1][2]),
               (quad[1][0] + sway, quad[1][1] + sway, quad[1][2] - h),
               (quad[0][0] - sway * .5, quad[0][1] - sway * .5, quad[0][2] - h), col)


def _wire_fence(m, pts):
    """Thin wire garden fence: posts every ~2.2 m and three wire runs."""
    posts = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(1, math.ceil(math.dist((x0, y0), (x1, y1)) / 2.2))
        for j in range(n):
            t = j / n
            posts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    posts.append(pts[-1])
    for px, py in posts:
        z = float(ground(px, py))
        m.tube("metal", [(px, py, z - .05), (px, py, z + 1.1)], .032, 5, WIRE)
    for h in (.35, .7, 1.05):
        run = [(px, py, float(ground(px, py)) + h) for px, py in posts]
        for i in range(len(run) - 1):
            m.tube("metal", [run[i], run[i + 1]], .012, 4, WIRE)


def _garden(m, S, cx, cy, rot, seed):
    """A tilled garden patch with three raised beds — the house yard's other half."""
    rr = rng(seed)
    patch = shapely.intersection(_rect(cx, cy, 4.6, 3.4, rot), S.walkable())
    z = float(ground(cx, cy))
    if not patch.is_empty: m.drape("soil", patch, .06, 3, SOIL)
    for u, v in ((-1.4, -.7), (.6, -.6), (0, .9)):
        bx, by = _loc(cx, cy, rot, u, v)
        m.box("wood", (bx, by, z + .14), (1.7, .8, .28), rot, color="#84735a")
        m.box("soil", (bx, by, z + .29), (1.56, .66, .04), rot, color="#6e5f49")


PATHS = [
    # the shop front (m1943325172): from the Mickiewicz pavement round its west and south face
    [(-583, 5174), (-580.5, 5171), (-578, 5166), (-577, 5161), (-573, 5156.5),
     (-567, 5155), (-561, 5155)],
    # the shed cluster: from the pavement by 3021-va to the sheds
    [(-434, 5174), (-437, 5173), (-440, 5172.5)],
    # along the warehouse lane, stopping before the w182530566 junction
    [(-479, 5122), (-487, 5120), (-495, 5118), (-501, 5117)],
    # the food kiosk corner by w1182090232
    [(-544, 5027), (-552, 5029), (-560, 5030), (-564.5, 5030.5)],
]

STAINS = [(-480, 5120, 2.0, "s1"), (-486, 5070, 2.5, "s2"), (-563, 5031, 1.5, "s3")]

ITEMS = [  # name, x, y, rot
    ("furniture/bench", -521, 5141.5, 250),
    ("furniture/bench", -543, 5145, 260),
    ("furniture/bench", -528, 5167, 270),
    ("furniture/bin_steel", -518.5, 5141, 0),
    ("furniture/bin_steel", -545.5, 5145.5, 0),
    ("furniture/bin_steel", -562.5, 5031, 0),
    ("furniture/picnic_table", -551, 5148, 20),
    ("furniture/container", -481.2, 5121.6, 76),
    ("furniture/container_green", -485.4, 5071, -14),
    ("furniture/trashbag", -479.8, 5120.2, 0),
    ("furniture/bike_rack", -563.5, 5031.5, 8),
]


def build(cell, m, lod):
    S = _Site(cell)
    _loop(m, S, -526, 5150, 36, 20)
    for pts in PATHS: _path(m, S, pts, step=4 if lod == 0 else 8)
    if lod == 0:
        for cx, cy, r, seed in STAINS: _stain(m, S, cx, cy, r, seed)
        _wire_fence(m, [(-421, 5152.8), (-416, 5153.2), (-413.8, 5158), (-414.2, 5164.5)])
        _clothesline(m, (-424, 5157), (-417, 5161), 2, "cl1")
        _clothesline(m, (-441, 5172), (-436.5, 5174.5), 1, "cl2")
        _garden(m, S, -418.6, 5156.8, 15, "gd1")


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