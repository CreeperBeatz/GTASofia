"""c43_14 - streets and courtyards: blk 36 and 31B/31V on 598/599, the tartan football
pitch in the east, the garage row, and the lane of 1940s houses (Kiril Bozhikov 1-4,
Boyan Magesnik 64/66) in the north.

Filled in here: a playground and clothes lines in the big north court, worn paths
between the blocks and to the pitch, benches and bins by the retail row on 598-ma,
garden fences and a hut in the old houses lane.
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
        if not self.box.buffer(.5).contains(Point(x, y)): return False
        if self.hs is not None and self.hs.buffer(.1 + r).covers(Point(x, y)): return False
        c = self.cls(x, y)
        return c is not None and c not in _BLOCK and not R.in_lane(x, y, .3 + r)

    def z(self, x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c or self.cls(x, y) or "yard", .06)


def _strip(m, S, pts, w, dz=.085):
    """worn dirt path: a soft strip laid only over yard / grass, above it, never over tarmac"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    keep = [q for q in (S.sf.get(k) for k in _YARDY) if q is not None]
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

    # ---- worn paths ---------------------------------------------------------------
    # blk 36 doors (north side) out to the court and the 598-ma pavement
    _strip(m, S, [(6870, 1246), (6870, 1262), (6866, 1276)], 1.6)
    # blk 31B along its south side, from the corner to the garage row
    _strip(m, S, [(6812, 1326), (6830, 1322), (6850, 1324), (6868, 1330)], 1.6)
    # the lane between the garage row and the old houses (dirt, used every day)
    _strip(m, S, [(6846, 1358), (6866, 1360), (6886, 1358), (6906, 1352)], 2.2)
    # from the retail row on 598-ma to the pitch gate
    _strip(m, S, [(6916, 1216), (6924, 1222), (6930, 1228)], 1.5)
    # blk 31V west door toward 599-ta
    _strip(m, S, [(6868, 1282), (6856, 1288), (6846, 1296)], 1.4)

    # ---- clothes lines and a sandbox in the north court ---------------------------
    _clothesline(m, S, 6836, 1352, 5, L=8.0, cloths=3)
    _clothesline(m, S, 6900, 1338, 95, L=7.0, cloths=2)
    _sandbox(m, S, 6854, 1354)
    _sandbox(m, S, 6916, 1306)

    # ---- huts ---------------------------------------------------------------------
    _hut(m, S, 6858, 1330, ang=90)
    _hut(m, S, 6810, 1272, ang=0)

    # ---- garden plots of the 1940s houses (Kiril Bozhikov 1-3A) --------------------
    # the houses are rotated diamonds; each complex gets an open U of low wire
    # fence along its south front, gate gap centred on the house axis
    for run in (
        # complex 1 (two joined houses, south corner ~6849, 1365.6)
        [(6844, 1364.6), (6844, 1361.8), (6848, 1361.8)],
        [(6850.5, 1361.8), (6857.5, 1361.8), (6857.5, 1364.6)],
        # complex 2 (south corner ~6860, 1377.1)
        [(6858.5, 1376.6), (6858.5, 1374.3), (6862, 1374.3)],
        [(6864.5, 1374.3), (6872.5, 1374.3), (6872.5, 1376.6)],
        # complex 3 (south corner ~6883, 1365; neighbour to the east)
        [(6875.5, 1365.1), (6875.5, 1362.3), (6881.5, 1362.3)],
        [(6884.5, 1362.3), (6887.5, 1362.3), (6887.5, 1365.1)],
    ):
        _wire_fence(m, S, run, h=.9, closed=False)


def place(cell):
    S = _Site(cell)
    r = rng(cell, "cells-place")
    out = []

    def put(name, x, y, rot=0.0, sc=1.0, kinds=("yard", "grass", "path_paved", "pavement")):
        if not S.free(x, y, .4): return
        c = S.cls(x, y)
        if c not in kinds: return
        out.append(("furniture/" + name, x, y, S.z(x, y, c), rot, sc))

    # ---- playground by the north court -------------------------------------------
    put("swing", 6866, 1348, rot=0, kinds=("yard", "grass"))
    put("slide", 6874, 1352, rot=160, kinds=("yard", "grass"))
    put("bench", 6860, 1344, rot=200)
    put("bin_steel", 6868, 1342, rot=r.uniform(0, 360))

    # ---- benches under the trees of the courts ------------------------------------
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    n = 0
    for p in trees:
        x, y = p["x"], p["y"]
        if not (6806 <= x <= 6946 and 1294 <= y <= 1400): continue
        if S.cls(x, y) not in ("yard", "grass"): continue
        a = r.uniform(0, 360)
        put("bench_iron" if n % 2 else "bench", x + 2.6 * math.cos(math.radians(a)), y + 2.6 * math.sin(math.radians(a)), rot=a + 180)
        n += 1
        if n >= 4: break

    # ---- pitch side: bench, bin, and the two by the retail row on 598-ma ----------
    put("bench", 6933, 1214, rot=90, kinds=("yard", "grass", "pavement"))
    put("bin_steel", 6940, 1216, rot=r.uniform(0, 360))
    put("bench_iron", 6906, 1214, rot=90, kinds=("yard", "grass", "pavement"))
    put("bin_stone", 6918, 1222, rot=r.uniform(0, 360))
    put("bike_rack", 6912, 1218, rot=0)

    # ---- bins by the block entrances and the garages ------------------------------
    put("bin_steel", 6866, 1248, rot=r.uniform(0, 360))     # blk 36 door
    put("bin_steel", 6818, 1326, rot=r.uniform(0, 360))     # blk 31B corner
    put("bin_stone", 6872, 1330, rot=r.uniform(0, 360))     # garage row
    put("bin_steel", 6850, 1290, rot=r.uniform(0, 360))     # blk 31V

    # ---- a bench and a table in the old houses lane --------------------------------
    put("bench", 6890, 1352, rot=270)
    put("picnic_table", 6846, 1366, rot=20, kinds=("yard", "grass"))
    return iter(out)