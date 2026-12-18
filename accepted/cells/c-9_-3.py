"""Courtyard life of the old village core, c-9_-3: the brook that crosses the
neighbourhood (bank + water, culverted under the roads), worn earth paths where
people cut across the grass, wood piles, clothes lines, kitchen-garden rows and
clipped hedges between the houses of Кавак, Лъвчето, Войнягово and Морени.
Benches and bins come from place(). Geometry only, everything on ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as RO

MARGIN = 3.0            # details stay this far inside the cell box
PAD_DZ = .10            # worn-earth pads: clear of the grass (.06) and yard patches
SOIL_TINTS = ("#acc4d8", "#a0b8cc", "#94aac0")     # cool greys: soil texture is russet, tints only darken
WOOD_TINT = "#9a7c50"
HEDGE_H = (0.9, 1.25)

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


class Yard:
    """surface lookup + a 'may something tall stand here' guard for one cell"""
    def __init__(self, cell):
        self.sf = surfaces(cell)
        bx = cell_box(cell).bounds
        self.box = sbox(bx[0] + MARGIN, bx[1] + MARGIN, bx[2] - MARGIN, bx[3] - MARGIN)
        big = sbox(*bx).buffer(30)
        self.blds = [b.poly().buffer(.25) for b in D.buildings if b.poly().intersects(big)]
        for g in self.blds: shapely.prepare(g)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def free(self, x, y, pad=.5):
        """True where a post, a pile or a hedge may stand: inside the box, out of
        the traffic lanes, out of every building."""
        if not shapely.contains(self.box, Point(x, y)): return False
        if RO.in_lane(x, y, pad): return False
        pt = Point(x, y)
        for g in self.blds:
            if shapely.contains(g, pt): return False
        return True

    def run_free(self, pts, pad=.5):
        return all(self.free(x, y, pad) for x, y in pts)


def _resample(P, step):
    """a polyline as points every ~step metres, following the terrain"""
    ls = LineString([p[:2] for p in P])
    n = max(2, int(ls.length / step) + 1)
    return [tuple(ls.interpolate(ls.length * k / n).coords[0]) for k in range(n + 1)]


def _wood_pile(m, x, y, ang, r):
    """a neat stack of firewood lying against a fence: two layers of logs"""
    z = ground(x, y)
    L = r.uniform(1.4, 2.0); rad = r.uniform(.10, .13)
    ca, sa = math.cos(ang), math.sin(ang)
    for layer, n in ((0, 4), (1, 3)):
        for k in range(n):
            off = (k - (n - 1) / 2) * rad * 2.15
            px, py = x - sa * off, y + ca * off
            pz = z + rad + layer * rad * 1.92
            m.tube("wood", [(px - ca * L / 2, py - sa * L / 2, pz), (px + ca * L / 2, py + sa * L / 2, pz)],
                   rad, sides=6, color=WOOD_TINT)


def _clothes_line(m, x, y, ang, r):
    """two steel posts and a wire, maybe a couple of cloths"""
    z = ground(x, y)
    L = r.uniform(4.5, 6.5); h = r.uniform(1.7, 2.0)
    ca, sa = math.cos(ang), math.sin(ang)
    for s in (-1, 1):
        px, py = x + ca * L / 2 * s, y + sa * L / 2 * s
        m.tube("metal", [(px, py, z), (px, py, z + h)], .035, sides=5, color="#8b8f8a")
    m.tube("metal", [(x - ca * L / 2, y - sa * L / 2, z + h), (x + ca * L / 2, y + sa * L / 2, z + h)],
           .012, sides=4, color="#6f7370")
    if r.random() < .6:                                   # cloths on the line
        for k in range(r.randint(2, 3)):
            t = r.uniform(-.3, .3) * L
            cx, cy = x + ca * t, y + sa * t
            w = r.uniform(.5, .8); d = r.uniform(.7, 1.0)
            col = r.choice(("#b9c0c4", "#c4b8a8", "#8fa0ae", "#c9c2b2"))
            m.quad("fabric", (cx - ca * w / 2, cy - sa * w / 2, z + h - .04),
                   (cx + ca * w / 2, cy + sa * w / 2, z + h - .04),
                   (cx + ca * w / 2 - sa * .06, cy + sa * w / 2 + ca * .06, z + h - .04 - d),
                   (cx - ca * w / 2 - sa * .06, cy - sa * w / 2 + ca * .06, z + h - .04 - d), col)


def _worn_patch(m, x, y, rr, r, lod=0):
    """bare earth where people cut across the grass"""
    g = Point(x, y).buffer(rr, resolution=10 if lod == 0 else 6)
    m.drape("soil", g, PAD_DZ, 4, r.choice(SOIL_TINTS))


def _garden_rows(m, x, y, ang, r):
    """a kitchen garden: soil bed with three rows of low greens"""
    ca, sa = math.cos(ang), math.sin(ang)
    L, W = r.uniform(2.8, 3.6), 1.5
    c = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in
         ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2), (-L / 2, -W / 2))]
    m.drape("soil", shapely.Polygon(c), PAD_DZ + .01, 4, r.choice(SOIL_TINTS))
    for k in (-1, 0, 1):
        v = k * .45
        p1 = (x + ca * (-L / 2 + .2) - sa * v, y + sa * (-L / 2 + .2) + ca * v)
        p2 = (x + ca * (L / 2 - .2) - sa * v, y + sa * (L / 2 - .2) + ca * v)
        m.ribbon("leaf", [p1, p2], .24, lambda xs, ys: ground(xs, ys) + PAD_DZ + .04,
                 color=r.choice(("#5c6a48", "#6a7a52", "#556344")))


def _hedge_row(m, P, lod, r):
    """a clipped hedge along a polyline, on the ground"""
    z = [ground(x, y) for x, y in P]
    kit.hedge(m, P, z, r.uniform(*HEDGE_H), lod, r, half=.34)


def _stream(cell, m, lod):
    """the brook: soil bank and water ribbon, cut where a road crosses (it runs under)"""
    l = next((l for l in D.in_cell("lines", cell) if l["kind"] == "waterway=stream"), None)
    if l is None: return
    g = LineString(l["pts"]).intersection(cell_box(cell))
    r = rng(cell, "stream")
    for q in getattr(g, "geoms", [g]):
        if q.is_empty or q.geom_type != "LineString" or q.length < 2: continue
        for seg in RO.clear(list(q.coords), .6):
            if len(seg) < 2: continue
            P = _resample(seg, 8.0)
            m.ribbon("soil", P, 2.1, lambda xs, ys: ground(xs, ys) + .07, r.choice(SOIL_TINTS))
            m.ribbon("water", P, 1.1, lambda xs, ys: ground(xs, ys) + .09, "#7e97a4")


def build(cell, m, lod):
    Y = Yard(cell)
    _stream(cell, m, lod)
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 1) < 1: continue
        ring = b["ring"]
        made = 0
        for e in b.get("edges") or []:
            if made >= 2: break
            i = e["i"]; L = e.get("len") or 0.0
            if L < 4 or (e.get("party") or 0) > .5: continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            nrm = e.get("normal") or (0.0, 0.0)
            t = np.array([q[0] - p[0], q[1] - p[1]], float); t /= np.linalg.norm(t) or 1
            ang = math.atan2(t[1], t[0])
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            rr = rng(b["id"], "yard", i)
            if rr.random() < .40: continue               # not every side gets an ornament
            off = 3.2 + rr.uniform(0, 2.3)
            x, y = mid[0] + nrm[0] * off, mid[1] + nrm[1] * off
            if Y.cls(x, y) not in ("grass", "yard"): continue
            if not Y.free(x, y, .7): continue
            kind = rr.choices(("hedge", "wood", "line", "patch", "beds"), (26, 22, 20, 22, 10))[0]
            if lod >= 1 and kind in ("wood", "line"):    # logs and wires are triangles: far views get pads/hedges instead
                kind = "patch" if rr.random() < .5 else "hedge"
            if kind == "hedge":
                hL = min(L * .62, 8.0)
                n_s = max(3, int(hL))
                P = [(x - t[0] * hL / 2 + t[0] * hL * k / n_s, y - t[1] * hL / 2 + t[1] * hL * k / n_s)
                     for k in range(n_s + 1)]
                if not Y.run_free(P, .6): continue
                _hedge_row(m, P, lod, rr)
            elif kind == "wood":
                wx, wy = x + t[0] * 1.3, y + t[1] * 1.3
                if not Y.run_free([(wx - math.cos(ang) * 1.1, wy - math.sin(ang) * 1.1),
                                   (wx + math.cos(ang) * 1.1, wy + math.sin(ang) * 1.1)], .5): continue
                _wood_pile(m, wx, wy, ang, rr)
            elif kind == "line":
                lL = rr.uniform(4.5, 6.5)
                if not Y.run_free([(x - t[0] * lL / 2, y - t[1] * lL / 2), (x + t[0] * lL / 2, y + t[1] * lL / 2)], .5): continue
                _clothes_line(m, x, y, ang, rr)
            elif kind == "patch":
                _worn_patch(m, x, y, rr.uniform(1.2, 2.2), rr, lod)
            else:
                if not Y.run_free([(x - t[0] * 1.9, y - t[1] * 1.9), (x + t[0] * 1.9, y + t[1] * 1.9)], .5): continue
                _garden_rows(m, x, y, ang, rr)
            made += 1


# ---------------------------------------------------------------- place()
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "parking": .0}


def place(cell):
    """benches and bins the map does not carry: by the school, at the steps,
    under the trees of Меча поляна"""
    Y = Yard(cell)
    r = rng(cell, "place")
    out = []

    def add(name, x, y, rot, target=None):
        c = Y.cls(x, y)
        if c in _BLOCK or not Y.free(x, y, .4): return
        z = ground(x, y) + _DZ.get(c, .06)
        if target: rot = math.degrees(math.atan2(target[1] - y, target[0] - x))
        out.append((name, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), round(.92 + .16 * r.random(), 3)))

    # school yard (Копрен 5): two benches and a bin by the entrance
    add("furniture/bench", -3410.6, -2035.8, 0, target=(-3412.9, -2031.6))
    add("furniture/bench", -3415.2, -2035.2, 0, target=(-3412.9, -2031.6))
    add("furniture/bin_steel", -3409.0, -2035.6, 0)
    # the steps road: a bench at the lower landing, one by the top landing
    add("furniture/bench", -3449.6, -2064.5, 0)
    add("furniture/bench", -3452.5, -2004.0, 0)
    # Меча поляна: benches under the trees by the cobbled lane
    add("furniture/bench", -3448.0, -2046.0, 0)
    add("furniture/bench_iron", -3442.7, -2025.2, 0)
    # Кавак: a bench and a picnic table in the open between the houses
    add("furniture/bench", -3492.0, -2135.0, 0)
    add("furniture/picnic_table", -3487.5, -2131.0, 20)
    add("furniture/bin_steel", -3489.0, -2138.0, 0)
    return out