"""c13_27 - Sveta Troitsa, north of Yosif Shrosmaier: blocks 365-370, 205/206, the
Shrosmaier marketplace strip, the SuperCoop corner and the courtyards between the slabs.

What the generic modules leave empty and this adds:
  - worn dirt paths from the staircase entrances into the courtyards (people's shortcuts)
  - the Пазар Щросмайер street market: tarpaulin stalls, crates, a bin
  - cafe terraces (parasol + table) in front of the two eat-streets shops
  - clothes lines in the north courtyard, benches by the playground, bike racks
  - two transformer huts and a waste corner by block 205
Sizes in metres; colours muted, dusty Sofia palette."""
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
        """True when the whole rotated rectangle (hw, hd half sizes) stands on free ground."""
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd), (0, -hd), (0, hd), (-hw, 0), (hw, 0)):
            if not self.free(x + u * c - v * s, y + u * s + v * c, margin): return False
        return True

    def ring_free(self, x, y, rad, n=8):
        return all(self.free(x + rad * math.cos(2 * math.pi * i / n), y + rad * math.sin(2 * math.pi * i / n), .1) for i in range(n))


def _path(S, m, pts, wd=1.7, dz=.09):
    """A worn dirt shortcut: a soft gravel ribbon on the terrain, never under a
    building or into a carriageway."""
    line = LineString(pts)
    poly = line.buffer(wd / 2, cap_style=2, join_style=1).intersection(S.box)
    for k in ("building", "carriageway", "cut", "tram_bed", "water"):
        g = S.sf.get(k)
        if g is not None and not g.is_empty: poly = poly.difference(g)
    if poly.is_empty: return
    m.drape("gravel", poly, dz, 2.0, "#d9d0bd")


def _stall(m, x, y, zg, rot, r):
    """One market stall: plank table, four posts, striped tarpaulin, crates of goods."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    W, Dp = 1.9, 1.3                                    # width along the street, depth
    def P(u, v, z): return (x + u * c - v * s, y + u * s + v * c, z)
    m.box("wood", P(0, 0, zg + .74), (W, .8, .05), rot, "#a8906e")
    for u in (-W / 2 + .1, W / 2 - .1):
        for v in (-.32, .32):
            m.box("wood", P(u, v, zg + .37), (.07, .07, .74), rot, "#8f7a5c")
    for u in (-W / 2 + .06, W / 2 - .06):
        for v in (-Dp / 2 + .06, Dp / 2 - .06):
            m.box("metal_dark", P(u, v, zg + 1.05), (.05, .05, 2.1), rot, "#4c4944")
    col = r.choice([("#b04a33", "#e6e1d4"), ("#3f6d8e", "#e6e1d4"), ("#5f7a4a", "#e6e1d4")])
    n = 5                                                # stripes across the tarpaulin
    for i in range(n):
        u0 = -W / 2 - .12 + (W + .24) * i / n; u1 = -W / 2 - .12 + (W + .24) * (i + 1) / n
        cc = col[0] if i % 2 == 0 else col[1]
        m.quad("fabric", P(u0, -Dp / 2 - .15, zg + 2.02), P(u1, -Dp / 2 - .15, zg + 2.02),
               P(u1, Dp / 2 + .15, zg + 2.3), P(u0, Dp / 2 + .15, zg + 2.3), cc)
        m.quad("fabric", P(u0, -Dp / 2 - .15, zg + 1.86), P(u1, -Dp / 2 - .15, zg + 1.86),
               P(u1, -Dp / 2 - .15, zg + 2.02), P(u0, -Dp / 2 - .15, zg + 2.02), cc)
    for _ in range(r.randrange(2, 5)):                   # crates of fruit / veg on the table
        u = r.uniform(-W / 2 + .3, W / 2 - .3); v = r.uniform(-.25, .25)
        cc = r.choice(["#a8452e", "#7a8a3f", "#c08a3a", "#8a5a3a"])
        m.box("plastic", P(u, v, zg + .84), (.42, .32, .18), rot + r.uniform(-8, 8), cc)


def _parasol(m, x, y, zg, r):
    """Cafe parasol + round table + two chairs."""
    h = 2.25
    m.box("metal_dark", (x, y, zg + h / 2), (.05, .05, h), 0, "#4a4741")
    rad, n = 1.25, 8
    col = r.choice(["#b8b2a4", "#a9b39a", "#c2a98e"])
    top = (x, y, zg + h + .12); rim = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        rim.append((x + rad * math.cos(a), y + rad * math.sin(a), zg + h - .3 + .08 * (i % 2)))
    for i in range(n):
        m.tri("fabric", [top, rim[i], rim[i + 1]], color=col)
    m.box("wood", (x, y, zg + .72), (.72, .72, .04), r.uniform(0, 180), "#b09a76")
    m.box("metal_dark", (x, y, zg + .36), (.06, .06, .72), 0, "#4a4741")
    for a in (r.uniform(0, 360), r.uniform(0, 360) + 180):
        cx, cy = x + .75 * math.cos(math.radians(a)), y + .75 * math.sin(math.radians(a))
        m.box("plastic", (cx, cy, zg + .44), (.36, .36, .05), a, "#7d8a92")
        m.box("plastic", (cx + .16 * math.cos(math.radians(a)), cy + .16 * math.sin(math.radians(a)), zg + .62), (.05, .36, .36), a, "#7d8a92")


def _clothes(m, S, x0, y0, x1, y1, r):
    """Two posts with two wires and a few hung pieces of laundry."""
    if not (S.free(x0, y0) and S.free(x1, y1)): return
    z0, z1 = S.z(x0, y0), S.z(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.box("metal_dark", (x, y, z + 1.1), (.06, .06, 2.2), 0, "#5a5751")
    for v in (2.05, 1.72):
        m.tube("metal_dark", [(x0, y0, z0 + v), (x1, y1, z1 + v - .12)], .008, 4, "#3f3d3a")
    d = math.hypot(x1 - x0, y1 - y0)
    if d < 3: return
    cols = ["#dcd8ce", "#5b6d8a", "#a8574a", "#c9c2ae", "#7a8a6a", "#e0dcd2"]
    for t in (r.uniform(.15, .85), r.uniform(.15, .85), r.uniform(.1, .9)):
        lx, ly = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        lz = z0 + (z1 - z0) * t + 1.72 - .12 * t
        w, h = r.uniform(.45, .7), r.uniform(.55, .8)
        m.quad("fabric", (lx - w / 2, ly, lz), (lx + w / 2, ly, lz), (lx + w / 2, ly, lz - h), (lx - w / 2, ly, lz - h), r.choice(cols))


def _tp(m, x, y, zg, rot=0):
    """A grey transformer hut (ТП) with a yellow warning sign."""
    m.box("concrete", (x, y, zg + 1.15), (2.4, 1.9, 2.3), rot, "#9d988d")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    dx, dy = c * 1.21, s * 1.21
    m.quad("metal_dark", (x + dx - s * .4, y + dy + c * .4, zg + .15), (x + dx + s * .4, y + dy - c * .4, zg + .15),
           (x + dx + s * .4, y + dy - c * .4, zg + 1.85), (x + dx - s * .4, y + dy + c * .4, zg + 1.85), "#57534c")
    m.quad("sign", (x + dx - s * .8 - c * .01, y + dy + c * .8, zg + 1.5), (x + dx + s * .8, y + dy - c * .8, zg + 1.5),
           (x + dx + s * .8, y + dy - c * .8, zg + 2.0), (x + dx - s * .8, y + dy + c * .8, zg + 2.0), "#d8b23a")


# ----------------------------------------------------------------- build
def build(cell, m, lod):
    S = _Site(cell)
    if lod > 1: return

    # ---- worn paths from the staircase entrances (edge normal, outward)
    for b in D.in_cell("buildings", cell):
        R0 = b.ring
        for e in (b.entrances or []):
            i = e["edge"]; p, q = R0[i], R0[(i + 1) % len(R0)]
            L = math.dist(p, q)
            if L < .5: continue
            t = min(max(e.get("at", 0), 0), L) / L
            ex, ey = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L          # outward normal (ring CCW)
            # walk out of the building onto free ground
            x, y = ex + nx * 1.2, ey + ny * 1.2
            if not S.free(x, y, .2): continue
            pts = [(x, y)]
            for _ in range(9):
                x += nx * 1.6; y += ny * 1.6
                if not S.free(x, y, .2): break
                pts.append((x, y))
            if len(pts) >= 3:
                _path(S, m, pts, wd=1.6)

    # ---- Пазар Щросмайер: a row of stalls along the marketplace strip
    mrk = next((a for a in D.in_cell("areas", cell) if (a.get("tags") or {}).get("name") == "Пазар Щросмайер"), None)
    if mrk and lod == 0:
        ring = [tuple(p) for p in (mrk.get("pts") or mrk.get("ring") or [])]
        if len(ring) >= 3:
            poly = Polygon(ring)
            a = (ring[0][0] + ring[1][0]) / 2, (ring[0][1] + ring[1][1]) / 2
            b2 = (ring[2][0] + ring[3][0]) / 2, (ring[2][1] + ring[3][1]) / 2
            for i in range(6):
                t = .08 + .84 * i / 5
                x = a[0] + (b2[0] - a[0]) * t; y = a[1] + (b2[1] - a[1]) * t
                # nudge toward the carriageway side of the strip
                ang = math.degrees(math.atan2(b2[1] - a[1], b2[0] - a[0])) + 90
                for off in (0, 2.2, 3.5, -2.2):
                    xx, yy = x + off * .42, y - off * .9
                    if S.fits(xx, yy, ang, 1.15, .85, .2) and poly.buffer(.5).contains(Point(xx, yy)):
                        _stall(m, xx, yy, S.z(xx, yy), ang, rng(round(xx * 3), round(yy * 3), "stall"))
                        break
            # a steel bin and a couple of crates at the market end
            for (cx, cy) in ((a[0] + 2.5, a[1] - 1.5), (b2[0] - 2.5, b2[1] + 1.5)):
                if S.free(cx, cy):
                    m.box("metal", (cx, cy, S.z(cx, cy) + .4), (.55, .55, .8), 12, "#6f7a72")

    # ---- cafe terraces in front of the eat shops: parasols by their doors
    if lod == 0:
        for b in D.in_cell("buildings", cell):
            door = None
            for e in (b.pois or []):
                if e.get("kind") in ("amenity=restaurant", "amenity=fast_food", "amenity=cafe"):
                    door = e; break
            if not door: continue
            i = door["edge"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
            L = math.dist(p, q)
            if L < .5: continue
            t = min(max(door.get("at", 0), 0), L) / L
            dx, dy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
            tx, ty = -ny, nx
            n_set = 0
            for dist in (2.2, 3.8, 1.7):
                for sgn in (-1.9, 1.9):
                    x, y = dx + nx * dist + tx * sgn, dy + ny * dist + ty * sgn
                    if n_set >= 2: break
                    if S.ring_free(x, y, 1.35):
                        _parasol(m, x, y, S.z(x, y), rng(b.id, "para%d" % n_set))
                        n_set += 1
                if n_set >= 2: break

    # ---- north courtyard: clothes lines, benches by the playground, transformer huts
    if lod == 0:
        _clothes(m, S, 838, 3962, 846, 3966, rng("cl", 1))
        _clothes(m, S, 842, 3970, 847, 3973, rng("cl", 2))
        _clothes(m, S, 834, 3972, 840, 3977, rng("cl", 3))
        for (tx, ty, tr) in ((826, 3948, 15), (832, 3982, 0), (862, 3988, 90)):
            if S.fits(tx, ty, tr, 1.3, 1.05, .3): _tp(m, tx, ty, S.z(tx, ty), tr)
        # waste corner by the 205 stair
        if S.free(916, 3939):
            m.box("metal", (916, 3939, S.z(916, 3939) + .6), (2.2, 1.1, 1.2), 118, "#66706a")
            m.box("wood", (917.5, 3938, S.z(917.5, 3938) + .5), (1.2, 1.0, 1.0), 118, "#8f7a5c")

    # ---- worn path along the shop frontage and around the north playground
    _path(S, m, [(899, 3862), (903, 3855), (908, 3847), (912, 3840)], wd=2.0)
    _path(S, m, [(930, 3934), (938, 3942), (946, 3948), (954, 3944)], wd=1.6)
    _path(S, m, [(821, 3985), (830, 3975), (840, 3966), (852, 3958)], wd=1.6)


# ----------------------------------------------------------------- props
def place(cell):
    S = _Site(cell)
    r = rng(cell, "props")
    # benches: by the playground, under the courtyard trees, along the shop frontage
    for (x, y, rot) in ((930, 3936, 120), (934, 3930, 60), (852, 3962, 200), (841, 3959, 20),
                        (906, 3845, 90), (901, 3858, 90), (899, 3852, 90)):
        if S.free(x, y):
            yield "furniture/bench", x, y, S.z(x, y), rot + r.uniform(-5, 5), 1.0
    # bike racks at the two long-slab stairs
    for (x, y, rot) in ((920, 3927, 118), (947, 3893, 118), (836, 3836, 112)):
        if S.free(x, y):
            yield "furniture/bike_rack", x, y, S.z(x, y), rot, 1.0
    # a stone bin by the SuperCoop corner and the tower entrance
    for (x, y) in ((962, 3890), (833, 3956)):
        if S.free(x, y):
            yield "furniture/bin_stone", x, y, S.z(x, y), r.uniform(0, 360), 1.0