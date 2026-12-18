"""c42_14 - streets and courtyards: school of OУ 109 "Hristo Smirnenski", the court of
blk 35 / 37 / tower 31A, the К. Божиков 18-28 cluster and the old houses by Marko Bochar.

Filled in here: fenced school yard with flag pole, worn paths, benches and a drinking
fountain; clothes lines and benches in the blk 35 court; a sandbox for the 18-22 court;
garden fences by the old houses; transformer huts.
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


def _flagpole(m, S, x, y, h=9.0):
    """school flag pole with the white-green-red tricolor hanging at half reach"""
    if not S.free(x, y, .5): return
    z = S.z(x, y)
    m.tube("metal", [(x, y, z), (x, y, z + h)], .06, 6, "#c9cbcd")
    m.tube("metal", [(x, y, z + h), (x + .5, y, z + h)], .03, 4, "#c9cbcd")     # the little cross arm
    w, v0 = 1.5, z + h - 2.2
    for i, c in enumerate(("#e8e6e0", "#3f7a4e", "#be4436")):
        m.quad("fabric", (x + .06, y - w / 2, v0 + (2 - i) * .42), (x + .06, y + w / 2, v0 + (2 - i) * .42),
               (x + .06, y + w / 2, v0 + (1 - i) * .42), (x + .06, y - w / 2, v0 + (1 - i) * .42), color=c)


# ================================================================================
def build(cell, m, lod):
    if lod > 0: return                                     # far away: nothing to see
    S = _Site(cell)

    # ---- school yard of OУ 109: two verified fence runs, flag pole, paths --------
    # (the yard is cut by two streets and flanked by rotated buildings; the
    #  east and south-east edges are bounded by the carriageway already)
    _flagpole(m, S, 6650, 1350)
    _wire_fence(m, S, [(6637, 1313.5), (6648.6, 1323.1)], h=1.1, gap=2.8, closed=False)    # south edge
    _wire_fence(m, S, [(6621.5, 1338), (6621.5, 1355)], h=1.1, gap=2.8, closed=False)        # west edge
    _strip(m, S, [(6650, 1368), (6651, 1345), (6652, 1317)], 2.0)           # entrance -> gate
    _strip(m, S, [(6620, 1340), (6650, 1338), (6688, 1340)], 1.5)           # across the yard
    _strip(m, S, [(6652, 1317), (6655, 1305), (6660, 1296)], 1.6)           # gate -> pavement

    # ---- blk 35 / tower 31A court (east) ----------------------------------------
    _strip(m, S, [(6763, 1282), (6763, 1300), (6760, 1320)], 1.6)           # blk 35 door south
    _strip(m, S, [(6745, 1330), (6765, 1345), (6782, 1355)], 1.4)           # toward the tower
    _clothesline(m, S, 6742, 1345, 100, L=7.0, cloths=3)
    _clothesline(m, S, 6775, 1330, 100, L=7.0, cloths=2)
    _hut(m, S, 6722, 1300, ang=90)
    _sandbox(m, S, 6790, 1318)

    # ---- К. Божиков 18-22 court (west middle) -----------------------------------
    _strip(m, S, [(6676, 1262), (6688, 1258), (6698, 1252)], 1.4)
    _sandbox(m, S, 6637, 1250.5)

    # ---- old houses by Marko Bochar / Kiril Bozhikov: small garden plots ---------
    # the two old houses are rotated diamonds; their fronts face south onto a thin
    # yard strip along the cell edge.  U-shaped wire runs, gate gap in the middle.
    for ring in (
        [(6623, 1204.5), (6623, 1201), (6631.5, 1201), (6631.5, 1204.5)],
        [(6639, 1204.7), (6639, 1201.2), (6647.5, 1201.2), (6647.5, 1204.7)],
    ):
        _wire_fence(m, S, ring, h=.9, closed=False)

    _hut(m, S, 6712, 1236, ang=0)


def place(cell):
    S = _Site(cell)
    r = rng(cell, "cells-place")
    out = []

    def put(name, x, y, rot=0.0, sc=1.0, kinds=("yard", "grass", "path_paved", "pavement")):
        if not S.free(x, y, .4): return
        c = S.cls(x, y)
        if c not in kinds: return
        out.append(("furniture/" + name, x, y, S.z(x, y, c), rot, sc))

    # ---- school yard: benches along the fence, bins, drinking fountain -----------
    put("bench_iron", 6626, 1322, rot=90)
    put("bench_iron", 6640, 1320, rot=90)
    put("bench", 6664, 1320, rot=90)
    put("bench", 6680, 1322, rot=90)
    put("bin_steel", 6646, 1318, rot=r.uniform(0, 360))
    put("bin_steel", 6657, 1318, rot=r.uniform(0, 360))
    put("drinking_fountain", 6641, 1366, rot=180, kinds=("yard",))
    put("info_board", 6660, 1366, rot=180, kinds=("yard",))

    # ---- benches under the trees of the block courts ----------------------------
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    n = 0
    for p in trees:
        x, y = p["x"], p["y"]
        if not (6712 <= x <= 6800 and 1298 <= y <= 1362): continue
        if S.cls(x, y) not in ("yard", "grass"): continue
        a = r.uniform(0, 360)
        put("bench_iron" if n % 2 else "bench", x + 2.6 * math.cos(math.radians(a)), y + 2.6 * math.sin(math.radians(a)), rot=a + 180)
        n += 1
        if n >= 4: break

    # ---- bins by the block entrances and the shops ------------------------------
    put("bin_steel", 6760, 1284, rot=r.uniform(0, 360))     # blk 35 door
    put("bin_stone", 6786, 1362, rot=r.uniform(0, 360))     # tower 31A
    put("bin_steel", 6690, 1252, rot=r.uniform(0, 360))     # K. Bozhikov 18 shop
    put("bin_steel", 6740, 1355, rot=r.uniform(0, 360))     # Slartinska 23 retail
    put("bench", 6745, 1368, rot=270)

    # ---- bike rack by the day-centre --------------------------------------------
    put("bike_rack", 6700, 1318, rot=0)
    return iter(out)