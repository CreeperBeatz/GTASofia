"""c13_26 - Sveta Troitsa east: the 18-storey tower 372 by Skopie/Gabrovo, the long
slabs 371 / 373 / 374, the Rakovski chitalishte, the Varna-street shops and the
garage rows; the tram line runs along the east edge.

Adds what the generic modules leave empty:
  - worn dirt paths from the stair entrances of 371 / 373 / 374 to the pavements
  - a small paved landing with benches and flowerbeds in front of the chitalishte
  - clothes lines between 373 and 374, benches by the tower, bike racks at the shops
  - a transformer hut by 374 and a waste corner behind 373
Sizes in metres; muted dusty palette."""
import math
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.mesh import Mesh

# ----------------------------------------------------------------- helpers
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


class _Site:
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.box = cell_box(cell)

    def cls(self, x, y):
        p = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and not g.is_empty and g.contains(p): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and not g.is_empty and g.contains(p): return k
        return None

    def free(self, x, y, margin=.4):
        if not self.box.contains(Point(x, y)): return False
        c = self.cls(x, y)
        if c is None or c in _BLOCK: return False
        return not R.in_lane(x, y, margin)

    def z(self, x, y):
        return ground(x, y) + _DZ.get(self.cls(x, y), 0.0)

    def fits(self, x, y, rot, hw, hd, margin=.15):
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd), (0, -hd), (0, hd), (-hw, 0), (hw, 0)):
            if not self.free(x + u * c - v * s, y + u * s + v * c, margin): return False
        return True

    def ring_free(self, x, y, rad, n=8):
        return all(self.free(x + rad * math.cos(2 * math.pi * i / n), y + rad * math.sin(2 * math.pi * i / n), .1) for i in range(n))


def _path(S, m, pts, wd=1.7, dz=.09, mat="gravel", col="#d9d0bd"):
    line = LineString(pts)
    poly = line.buffer(wd / 2, cap_style=2, join_style=1).intersection(S.box)
    for k in ("building", "carriageway", "cut", "tram_bed", "water"):
        g = S.sf.get(k)
        if g is not None and not g.is_empty: poly = poly.difference(g)
    if poly.is_empty: return
    m.drape(mat, poly, dz, 2.0, col)


def _clothes(m, S, x0, y0, x1, y1, r):
    if not (S.free(x0, y0) and S.free(x1, y1)): return
    z0, z1 = S.z(x0, y0), S.z(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.box("metal_dark", (x, y, z + 1.1), (.06, .06, 2.2), 0, "#5a5751")
    for v in (2.05, 1.72):
        m.tube("metal_dark", [(x0, y0, z0 + v), (x1, y1, z1 + v - .12)], .008, 4, "#3f3d3a")
    if math.hypot(x1 - x0, y1 - y0) < 3: return
    cols = ["#dcd8ce", "#5b6d8a", "#a8574a", "#c9c2ae", "#7a8a6a", "#e0dcd2"]
    for t in (r.uniform(.15, .85), r.uniform(.15, .85), r.uniform(.1, .9)):
        lx, ly = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        lz = z0 + (z1 - z0) * t + 1.72 - .12 * t
        w, h = r.uniform(.45, .7), r.uniform(.55, .8)
        m.quad("fabric", (lx - w / 2, ly, lz), (lx + w / 2, ly, lz), (lx + w / 2, ly, lz - h), (lx - w / 2, ly, lz - h), r.choice(cols))


def _tp(m, x, y, zg, rot=0):
    m.box("concrete", (x, y, zg + 1.15), (2.4, 1.9, 2.3), rot, "#9d988d")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    dx, dy = c * 1.21, s * 1.21
    m.quad("metal_dark", (x + dx - s * .4, y + dy + c * .4, zg + .15), (x + dx + s * .4, y + dy - c * .4, zg + .15),
           (x + dx + s * .4, y + dy - c * .4, zg + 1.85), (x + dx - s * .4, y + dy + c * .4, zg + 1.85), "#57534c")
    m.quad("sign", (x + dx - s * .8, y + dy + c * .8, zg + 1.5), (x + dx + s * .8, y + dy - c * .8, zg + 1.5),
           (x + dx + s * .8, y + dy - c * .8, zg + 2.0), (x + dx - s * .8, y + dy + c * .8, zg + 2.0), "#d8b23a")


def _flowerbed(m, S, x0, y0, x1, y1, r):
    """A low brick-edged bed with dry grass and a few leaf tufts."""
    if not all(S.free(x, y, .1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))): return
    z = ground(x0, y0)
    w, d = x1 - x0, y1 - y0
    m.box("brick", ((x0 + x1) / 2, y0, z + .12), (w + .3, .15, .24), 0, "#9a6a52")
    m.box("brick", ((x0 + x1) / 2, y1, z + .12), (w + .3, .15, .24), 0, "#9a6a52")
    m.box("brick", (x0, (y0 + y1) / 2, z + .12), (.15, d, .24), 0, "#9a6a52")
    m.box("brick", (x1, (y0 + y1) / 2, z + .12), (.15, d, .24), 0, "#9a6a52")
    m.drape("soil", Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), .16, 1.0, "#8a7a64")
    for _ in range(int(w * d * .8)):
        fx, fy = r.uniform(x0 + .2, x1 - .2), r.uniform(y0 + .2, y1 - .2)
        h = r.uniform(.15, .4)
        cc = r.choice(["#6a7a4a", "#7a8a55", "#8a9a60"])
        m.quad("leaf", (fx - .12, fy, z + .16), (fx + .12, fy, z + .16), (fx + .08, fy, z + .16 + h), (fx - .08, fy, z + .16 + h), cc,
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


# ----------------------------------------------------------------- build
def build(cell, m, lod):
    S = _Site(cell)
    if lod > 1: return

    # ---- worn paths from the staircase entrances
    for b in D.in_cell("buildings", cell):
        R0 = b.ring
        for e in (b.entrances or []):
            i = e["edge"]; p, q = R0[i], R0[(i + 1) % len(R0)]
            L = math.dist(p, q)
            if L < .5: continue
            t = min(max(e.get("at", 0), 0), L) / L
            ex, ey = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
            x, y = ex + nx * 1.2, ey + ny * 1.2
            if not S.free(x, y, .2): continue
            pts = [(x, y)]
            for _ in range(9):
                x += nx * 1.6; y += ny * 1.6
                if not S.free(x, y, .2): break
                pts.append((x, y))
            if len(pts) >= 3:
                _path(S, m, pts, wd=1.6)

    if lod != 0: return

    # ---- chitalishte: paved landing on the strip south of it, benches, two flowerbeds
    if S.free(812, 3652):
        m.drape("paving_slab", Polygon([(807.5, 3649.5), (816.5, 3649.5), (816.5, 3654.0), (807.5, 3654.0)]), .10, 1.0, "#d6d2c8")
        _flowerbed(m, S, 802.5, 3652.5, 808.0, 3656.0, rng("fb", 1))
        _flowerbed(m, S, 818.5, 3648.5, 823.0, 3652.0, rng("fb", 2))

    # ---- tower 372 foot: a paved strip with benches on the yard south of Skopie
    if S.free(940, 3715):
        _path(S, m, [(930, 3716), (940, 3715), (950, 3716)], wd=2.2, dz=.10, mat="paving_slab", col="#d6d2c8")

    # ---- clothes lines between 373 and 374, waste corner north of 373
    _clothes(m, S, 902, 3668, 910, 3671, rng("cl", 1))
    _clothes(m, S, 906, 3662, 914, 3665, rng("cl", 2))
    if S.fits(898, 3663, 80, 1.3, 1.05, .3): _tp(m, 898, 3663, S.z(898, 3663), 80)
    if S.free(928, 3705):
        m.box("metal", (928, 3705, S.z(928, 3705) + .6), (2.2, 1.1, 1.2), 105, "#66706a")
        m.box("plastic", (929.8, 3704, S.z(929.8, 3704) + .3), (.7, .7, .6), 30, "#3a3a38")

    # ---- worn path along the shop frontage north of the tower
    _path(S, m, [(936, 3759), (930, 3748), (927, 3741)], wd=1.8)


# ----------------------------------------------------------------- props
def place(cell):
    S = _Site(cell)
    r = rng(cell, "props")
    # benches: chitalishte landing, tower foot, by the shops, by 374
    for (x, y, rot) in ((811, 3651, 180), (821, 3647, 90), (932, 3713.5, 180), (948, 3714, 160),
                        (948, 3757, 90), (908, 3652, 75), (872, 3720, 285)):
        if S.free(x, y):
            yield "furniture/bench", x, y, S.z(x, y), rot + r.uniform(-5, 5), 1.0
    # bike racks at the shops, the tower stair and the crossing by the judo club
    for (x, y, rot) in ((940, 3757, 90), (938, 3688, 100), (862, 3712.5, 0)):
        if S.free(x, y):
            yield "furniture/bike_rack", x, y, S.z(x, y), rot, 1.0
    for (x, y) in ((817, 3651.5), (938, 3724), (905, 3668)):
        if S.free(x, y):
            yield "furniture/bin_steel", x, y, S.z(x, y), r.uniform(0, 360), 1.0