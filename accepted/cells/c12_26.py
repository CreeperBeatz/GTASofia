"""c12_26 - Sveta Troitsa west: school "Sveta Sofia" 33 / "Konstantin Velchkov" 45 on
Plovdiv str., tower 350, blocks 350A, 368, 377, 378 and the garage rows.

Adds what the generic modules leave empty:
  - the school yard: a paved cross of paths, the flagpole on its paving, benches,
    bike racks, a row of bollards where the yard meets Varna str., litter bins
  - worn dirt paths from the stair entrances of 377 / 378 / 368 / 350A
  - clothes lines and benches in the 378 courtyard, a transformer hut
Sizes in metres; muted dusty palette."""
import math
from shapely.geometry import Point, LineString, Polygon, box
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


def _flagpole(m, x, y, zg):
    """A school flagpole on a small concrete disc, tricolour flag (white/green/red)."""
    m.drape("concrete", Point(x, y).buffer(1.1), .12, 1.0, "#a9a49a")
    z = zg + .12
    m.box("metal", (x, y, z + 4.5), (.09, .09, 9.0), 0, "#8f8b82")
    m.box("metal_dark", (x, y, z + .1), (.3, .3, .2), 0, "#57534c")
    for (za, zb, cc) in ((8.6, 8.28, "#e8e4da"), (8.28, 7.96, "#3d7a52"), (7.96, 7.64, "#b04a33")):
        m.quad("fabric", (x, y, z + za), (x + 1.5, y + .18, z + za - .15), (x + 1.5, y + .18, z + zb - .15), (x, y, z + zb), cc)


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


def _court(m, S, cx, cy, L, W, exclude=()):
    """A school PE court: dusty green slab, white lines, two hoops. L along x.
    `exclude` are shared-module tree trunks the site check cannot see."""
    if not S.free(cx, cy, .5): return
    hw, hd = L / 2, W / 2
    for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd), (0, -hd), (0, hd), (-hw, 0), (hw, 0)):
        if not S.free(cx + u, cy + v, .3): return
    for tx, ty in exclude:
        if tx > cx - hw - 1.4 and tx < cx + hw + 1.4 and ty > cy - hd - 1.4 and ty < cy + hd + 1.4: return
    zg = ground(cx, cy)
    m.drape("sport", box(cx - hw, cy - hd, cx + hw, cy + hd), .12, 3.0, "#5c7a66")
    z = zg + .145
    lw = .12                                              # line width
    def rect(x0, y0, x1, y1, col="#dcdad0"):
        m.quad("marking", (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), col)
    rect(cx - hw + .3, cy - hd + .3, cx + hw - .3, cy - hd + .3 + lw)
    rect(cx - hw + .3, cy + hd - .3 - lw, cx + hw - .3, cy + hd - .3)
    rect(cx - hw + .3, cy - hd + .3, cx - hw + .3 + lw, cy + hd - .3)
    rect(cx + hw - .3 - lw, cy - hd + .3, cx + hw - .3, cy + hd - .3)
    rect(cx - lw / 2, cy - hd + .3, cx + lw / 2, cy + hd - .3)   # halfway
    r = 1.8                                            # centre circle
    for i in range(16):
        a = 2 * math.pi * i / 16
        mx, my = cx + r * math.cos(a + math.pi / 16), cy + r * math.sin(a + math.pi / 16)
        ln = 2 * r * math.sin(math.pi / 16)
        c, s = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        du, dv = c * ln / 2, s * ln / 2
        m.quad("marking", (mx - du - (-s) * lw / 2, my - dv - c * lw / 2, z), (mx + du - (-s) * lw / 2, my + dv - c * lw / 2, z),
               (mx + du + (-s) * lw / 2, my + dv + c * lw / 2, z), (mx - du + (-s) * lw / 2, my - dv + c * lw / 2, z), "#dcdad0")
    for sgn in (-1, 1):                                 # hoops at both ends
        hx = cx + sgn * (hw - .6)
        m.box("metal_dark", (hx, cy, zg + 1.6), (.14, .14, 3.2), 0, "#55524b")
        m.box("pvc", (hx - sgn * .25, cy, zg + 3.35), (.06, 1.35, 1.0), 0, "#e8e6df")
        m.box("metal_dark", (hx - sgn * .55, cy, zg + 3.02), (.5, .42, .05), 0, "#9a5a38")


def _tp(m, x, y, zg, rot=0):
    m.box("concrete", (x, y, zg + 1.15), (2.4, 1.9, 2.3), rot, "#9d988d")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    dx, dy = c * 1.21, s * 1.21
    m.quad("metal_dark", (x + dx - s * .4, y + dy + c * .4, zg + .15), (x + dx + s * .4, y + dy - c * .4, zg + .15),
           (x + dx + s * .4, y + dy - c * .4, zg + 1.85), (x + dx - s * .4, y + dy + c * .4, zg + 1.85), "#57534c")
    m.quad("sign", (x + dx - s * .8, y + dy + c * .8, zg + 1.5), (x + dx + s * .8, y + dy - c * .8, zg + 1.5),
           (x + dx + s * .8, y + dy - c * .8, zg + 2.0), (x + dx - s * .8, y + dy + c * .8, zg + 2.0), "#d8b23a")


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

    # ---- school yard: a paved T of paths at the flagpole, benches, bike racks
    fx, fy = 766, 3714
    if S.free(fx, fy):
        _path(S, m, [(764, 3748), (764, 3740), (766, 3730), (fx, fy)], wd=2.4, dz=.10, mat="paving_slab", col="#d6d2c8")
        _path(S, m, [(fx, fy), (764, 3706), (761, 3696), (760, 3687)], wd=2.4, dz=.10, mat="paving_slab", col="#d6d2c8")
        _path(S, m, [(fx, fy), (788, 3715), (800, 3719)], wd=2.4, dz=.10, mat="paving_slab", col="#d6d2c8")
        _flagpole(m, fx, fy, ground(fx, fy))
        # bollards along the yard's east edge toward Varna str.
        for (bx, by) in ((790, 3704), (792, 3714), (794, 3724), (794, 3734), (792, 3744)):
            if S.free(bx, by, .2):
                m.box("metal", (bx, by, S.z(bx, by) + .45), (.11, .11, .9), 0, "#6a7168")
    # the PE court on the flat yard NE of the flagpole, between the tree rows
    _court(m, S, 779, 3724, 26, 14, exclude=[(795.5, 3719.6), (792.7, 3710.0), (777.2, 3710.1), (768.4, 3698.1)])

    # ---- 378 courtyard (east of the slab): clothes lines, a bench, waste corner
    _clothes(m, S, 661, 3710, 667, 3719, rng("cl", 1))
    _clothes(m, S, 672, 3726, 679, 3735, rng("cl", 2))
    if S.fits(668, 3692, 20, 1.3, 1.05, .3): _tp(m, 668, 3692, S.z(668, 3692), 20)
    if S.free(684, 3748):
        m.box("metal", (684, 3748, S.z(684, 3748) + .6), (2.2, 1.1, 1.2), 35, "#66706a")
        m.box("plastic", (685.6, 3747, S.z(685.6, 3747) + .3), (.7, .7, .6), 20, "#3a3a38")

    # ---- tower 350 front: a small paved landing on its south side
    if S.free(694, 3610):
        _path(S, m, [(688, 3612), (694, 3609), (701, 3612)], wd=2.2, dz=.10, mat="paving_slab", col="#d6d2c8")

    # ---- worn path along the west edge of 368
    _path(S, m, [(764, 3772), (762, 3760), (760, 3750)], wd=1.6)


# ----------------------------------------------------------------- props
def place(cell):
    S = _Site(cell)
    r = rng(cell, "props")
    # benches: school yard, 378 courtyard, tower 350 landing
    for (x, y, rot) in ((768, 3746, 150), (766, 3701, 90), (796, 3736, 300), (664, 3712, 30),
                        (674, 3728, 60), (698, 3611, 0), (748, 3752, 160)):
        if S.free(x, y):
            yield "furniture/bench", x, y, S.z(x, y), rot + r.uniform(-5, 5), 1.0
    # bike racks by the school gate and in the 378 courtyard
    for (x, y, rot) in ((763.5, 3705, 0), (641, 3698, 35), (711, 3744, 155)):
        if S.free(x, y):
            yield "furniture/bike_rack", x, y, S.z(x, y), rot, 1.0
    for (x, y) in ((763.5, 3727), (770, 3696), (661, 3707)):
        if S.free(x, y):
            yield "furniture/bin_steel", x, y, S.z(x, y), r.uniform(0, 360), 1.0