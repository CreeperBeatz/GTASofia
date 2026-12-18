"""c43_13 - streets and courtyards of blk 28-41 (Hristo Smirnenski North).

The generic modules draw the blocks, roads and trees. This file fills what they leave
empty: worn dirt paths between the blocks, benches and bins in the courtyards,
clothes lines, a sandbox by blk 38, a transformer hut, the dirt yard in front of the
garage row on Ivan Sergiev, and small fenced garden plots by the houses.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- helpers (each cell file stands alone; copied, not imported) ------------------
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "parking": 0.0, "bare": 0.0, "industrial": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_YARDY = ("yard", "grass", "bare", "path_unpaved", "dirt", "soil", "playground")


class _Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self.box = cell_box(cell)
        self._cache = {}
        # union of building footprints near this cell: nothing may stand inside
        hs = None
        big = self.box.buffer(2.0)
        for b in D.buildings:
            p = b.poly()
            if not big.intersects(p): continue
            hs = p if hs is None else hs.union(p)
        self.hs = hs

    def cls(self, x, y):
        k = (round(x, 1), round(y, 1))
        if k in self._cache: return self._cache[k]
        pt = Point(x, y); out = None
        for c in _BLOCK:
            g = self.sf.get(c)
            if g is not None and shapely.covers(g, pt): out = c; break
        if out is None:
            for c, g in self.sf.items():
                if c not in _BLOCK and g is not None and shapely.covers(g, pt): out = c; break
        self._cache[k] = out
        return out

    def free(self, x, y, r=0.0):
        """inside the cell, not on a building / road / water"""
        if not self.box.buffer(.5).contains(Point(x, y)): return False
        if self.hs is not None and self.hs.buffer(.1 + r).covers(Point(x, y)): return False
        c = self.cls(x, y)
        return c is not None and c not in _BLOCK and not R.in_lane(x, y, .3 + r)

    def z(self, x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c or self.cls(x, y) or "yard", .06)


def _strip(m, S, pts, w, dz=.085):
    """worn dirt path: a soft strip laid only over yard / grass, above it, never over tarmac"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    keep = [S.sf.get(k) for k in _YARDY]
    keep = [q for q in keep if q is not None]
    if not keep: return
    u = shapely.union_all(keep)
    if S.hs is not None: u = u.difference(S.hs)
    for k in _BLOCK:
        q = S.sf.get(k)
        if q is not None: u = u.difference(q)
    g = shapely.intersection(g, u)
    if g.is_empty or g.area < 4: return
    m.drape("soil", g, dz=dz, step=4.0, color="#9a9184")


def _clothesline(m, S, x, y, ang, L=9.0, r=None, cloths=3):
    """two steel poles with three sagging wires and a few hung cloths"""
    r = r or rng(x, y, "cl")
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    # the whole line (poles, sagging wires, cloths) must sit on free ground:
    # sample it densely so nothing hangs over a lane or into a building
    n = max(2, int(L / .5) + 1)
    for k in range(n):
        s = k / (n - 1) - .5
        if not S.free(x + ux * L * s, y + uy * L * s, .3): return
    z0 = float(ground(x, y))
    for s in (-.5, .5):
        px, py = x + ux * L * s, y + uy * L * s
        pz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.3)], .045, 5, "#5d6165")
    for h in (2.05, 1.8, 1.55):
        sag = .12 + .05 * r.random()
        mid = (x, y, z0 + h - sag)
        e1 = (x - ux * L / 2, y - uy * L / 2, z0 + h)
        e2 = (x + ux * L / 2, y + uy * L / 2, z0 + h)
        m.tube("metal", [e1, mid, e2], .012, 4, "#8a8d90")
    cols = ["#c8c2b4", "#7d8ea0", "#b06a5a", "#9aa77c", "#d8d2c2"]
    for i in range(cloths):
        t = (i + .5) / cloths + (r.random() - .5) * .12
        cx, cy = x + ux * L * (t - .5), y + uy * L * (t - .5)
        w = .5 + .35 * r.random(); h = .8 + .5 * r.random()
        zz = z0 + 2.0 - .1
        nx, ny = -uy * .06, ux * .06
        m.quad("fabric", (cx - ux * w / 2, cy - uy * w / 2, zz), (cx + ux * w / 2, cy + uy * w / 2, zz),
               (cx + ux * w / 2 + nx, cy + uy * w / 2 + ny, zz - h), (cx - ux * w / 2 + nx, cy - uy * w / 2 + ny, zz - h),
               color=r.choice(cols))


def _hut(m, S, x, y, ang=0.0):
    """the grey transformer / commutation hut every block yard has"""
    if not S.free(x, y, 1.2): return
    z = S.z(x, y)
    a = math.radians(ang)
    m.box("concrete_panel", (x, y, z + .8), (1.6, 1.1, 1.6), rot=math.degrees(a), color="#a9a89e")
    m.box("metal", (x, y, z + 1.66), (1.7, 1.2, .12), rot=math.degrees(a), color="#8f8f88")


def _sandbox(m, S, x, y, r=None):
    """timber-edged sandbox with sand inside"""
    r = r or rng(x, y, "sand")
    s = 2.2 + .6 * r.random()
    h = s / 2 + .25
    for dx, dy in ((0, 0), (-h, -h), (h, -h), (-h, h), (h, h)):
        if not S.free(x + dx, y + dy, .3): return
    z = S.z(x, y)
    for dx, dy, sx, sy in ((0, -s / 2, s + .2, .1), (0, s / 2, s + .2, .1), (-s / 2, 0, .1, s), (s / 2, 0, .1, s)):
        m.box("wood", (x + dx, y + dy, z + .14), (sx, sy, .28), color="#8a6a48")
    m.polygon("sand", [(x - s / 2, y - s / 2), (x + s / 2, y - s / 2), (x + s / 2, y + s / 2), (x - s / 2, y + s / 2)], z=z + .10)


def _wire_fence(m, S, ring, h=1.0, gap=2.6, closed=True):
    """low wire fence: steel posts and three wires (garden plots, yard edges)"""
    pts = list(ring)
    if closed and pts and pts[0] != pts[-1]: pts.append(pts[0])
    for i in range(len(pts) - 1):
        p, q = pts[i], pts[i + 1]
        L = math.dist(p, q)
        if L < .3: continue
        # the whole run (posts + wires) must sit on free ground; skip it otherwise
        ns = max(2, int(L / .4) + 1)
        ok = True
        for k in range(ns):
            t = k / (ns - 1)
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            if not S.free(px, py, .15): ok = False; break
        if not ok: continue
        n = max(1, int(L / gap))
        for k in range(n + 1):
            t = k / n
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            pz = float(ground(px, py))
            m.tube("metal_dark", [(px, py, pz), (px, py, pz + h)], .03, 4, "#6a6e72")
        for hh in (.35, .65, .95):
            m.tube("metal", [(p[0], p[1], float(ground(*p)) + hh), (q[0], q[1], float(ground(*q)) + hh)], .011, 4, "#9a9da0")


# ================================================================================
def build(cell, m, lod):
    if lod > 0: return                                     # far away: nothing to see
    S = _Site(cell)
    r = rng(cell, "cells")

    # ---- worn paths people actually take --------------------------------------
    # from the CBA / retail front across the yard to blk 40A and the pavement
    _strip(m, S, [(6860, 1116), (6872, 1112), (6886, 1112), (6900, 1116)], 1.6)
    # blk 38 group: from the entrance door to the north edge
    _strip(m, S, [(6852, 1168), (6856, 1180), (6860, 1192)], 1.4)
    # along the garage row on Ivan Sergiev (the dirt lane they use every day)
    _strip(m, S, [(6944, 1128), (6950, 1146), (6952, 1166), (6948, 1186)], 2.4)
    # from the 28B yard to the parking at the south end
    _strip(m, S, [(6872, 1042), (6890, 1030), (6906, 1018)], 1.5)
    # blk 41 / 41A between the blocks
    _strip(m, S, [(6836, 1096), (6852, 1092), (6866, 1096)], 1.3)

    # ---- clothes lines in the two big yards ------------------------------------
    if S.free(6868, 1114): _clothesline(m, S, 6868, 1114, 10, L=8.0, cloths=3)
    if S.free(6856, 1196, .5): _clothesline(m, S, 6856, 1196, 5, L=7.0, cloths=2)

    # ---- sandbox and hut by blk 38 ---------------------------------------------
    _sandbox(m, S, 6847, 1194.5)
    _hut(m, S, 6888, 1120, ang=90)
    _hut(m, S, 6826, 1156, ang=0)

    # ---- small fenced garden plots by the houses on Boris Novoselski -------------
    # front lines at y=1165.2 with gate gaps at x~6927.4 and x~6935.4
    for (x0, x1) in ((6922.8, 6926.0), (6928.8, 6934.0), (6936.8, 6939.4)):
        _wire_fence(m, S, [(x0, 1165.2), (x1, 1165.2)], h=.9, closed=False)


def place(cell):
    S = _Site(cell)
    r = rng(cell, "cells-place")
    out = []

    def put(name, x, y, rot=0.0, sc=1.0, kinds=("yard", "grass", "path_paved", "pavement")):
        if not S.free(x, y, .4): return
        c = S.cls(x, y)
        if c not in kinds: return
        out.append(("furniture/" + name, x, y, S.z(x, y, c), rot, sc))

    # ---- benches under the trees of the two big yards ---------------------------
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    n = 0
    for p in trees:
        x, y = p["x"], p["y"]
        if not (6800 <= x <= 6910 and 1070 <= y <= 1200): continue
        if S.cls(x, y) not in ("yard", "grass"): continue
        a = r.uniform(0, 360)
        put("bench_iron" if n % 2 else "bench", x + 2.6 * math.cos(math.radians(a)), y + 2.6 * math.sin(math.radians(a)), rot=a + 180)
        n += 1
        if n >= 5: break

    # ---- bins by the shops and the block entrances ------------------------------
    put("bin_steel", 6856, 1118, rot=r.uniform(0, 360))     # CBA front
    put("bin_steel", 6902, 1130, rot=r.uniform(0, 360))     # blk 40A corner
    put("bin_stone", 6846, 1162, rot=r.uniform(0, 360))     # blk 38
    put("bin_steel", 6946, 1150, rot=r.uniform(0, 360))     # garage row
    put("bin_steel", 6872, 1040, rot=r.uniform(0, 360))     # 28B yard

    # ---- a table and a bench by the sandbox -------------------------------------
    put("bench", 6851, 1195, rot=180)
    put("picnic_table", 6842, 1196.5, rot=30, kinds=("yard", "grass"))

    # ---- bike rack by the retail -------------------------------------------------
    put("bike_rack", 6866, 1114, rot=95)
    return iter(out)