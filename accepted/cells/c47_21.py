"""c47_21 - streets and courtyards south of бул. Ботевградско шосе.

A village-type quarter: single-storey lime-wash houses on deep plots, two garage
co-ops, a 1965 brick block, the AutoPro warehouse-office and the Lukoil canopy on
the service roads. The generic modules draw houses, roads and trees; this file fills
what they leave empty: worn dirt paths through the plots, concrete aprons in front
of the garage doors, fuel pumps under the canopy (no brand - the atlas has no ЛУКОЙЛ
cell and we never invent logos), clothes lines in the yard gaps, two flower beds,
a bench under the poplars of the east wedge, and bins by the shops.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.mesh import Wall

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
    g = shapely.intersection(g, shapely.union_all(keep))
    if g.is_empty or g.area < 4: return
    m.drape("soil", g, dz=dz, step=4.0, color="#b7a98f")


def _clothesline(m, S, x, y, ang, L=9.0, r=None, cloths=3):
    """two steel poles with three sagging wires and a few hung cloths"""
    r = r or rng(x, y, "cl")
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    z0 = float(ground(x, y))
    for s in (-.5, .5):
        px, py = x + ux * L * s, y + uy * L * s
        pz = float(ground(px, py))
        m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.3)], .035, 5, "#5d6165")
    for h in (2.05, 1.8, 1.55):
        sag = .12 + .05 * r.random()
        mid = (x, y, z0 + h - sag)
        e1 = (x - ux * L / 2, y - uy * L / 2, z0 + h)
        e2 = (x + ux * L / 2, y + uy * L / 2, z0 + h)
        m.tube("metal", [e1, mid, e2], .008, 4, "#8a8d90")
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


def _apron(m, S, p, q, nrm, w=2.8, ext=.6):
    """concrete apron in front of a garage door wall (p->q is the wall, nrm outward)"""
    L = math.dist(p, q)
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    a = (p[0] - ux * ext, p[1] - uy * ext)
    b = (q[0] + ux * ext, q[1] + uy * ext)
    nx, ny = nrm
    ring = [a, b, (b[0] + nx * w, b[1] + ny * w), (a[0] + nx * w, a[1] + ny * w)]
    g = shapely.Polygon(ring)
    keep = [S.sf.get(k) for k in ("yard", "grass", "path_unpaved", "bare")]
    keep = [k for k in keep if k is not None]
    g = shapely.intersection(g, shapely.union_all(keep))
    if g.is_empty or g.area < 2: return
    m.drape("concrete", g, dz=.03, step=4.0, color="#a9a59b")


def _flowerbed(m, S, x, y, ang, L=6.0, W=1.3, r=None):
    """low concrete curb, dark soil, a scatter of dull flower tufts"""
    r = r or rng(x, y, "bed")
    if not S.free(x, y, .8): return
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    z = float(ground(x, y))
    # curb: four thin boxes around the ring
    for (ox, oy, sx, sy) in ((0, -W / 2, L + .16, .16), (0, W / 2, L + .16, .16), (-L / 2, 0, .16, W), (L / 2, 0, .16, W)):
        m.box("concrete", (x + ux * ox + nx * oy, y + uy * ox + ny * oy, z + .12),
              (sx, sy, .24), rot=ang, color="#b0aca1")
    ring = [(x + ux * sx * L / 2 + nx * sy * W / 2, y + uy * sx * L / 2 + ny * sy * W / 2)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.polygon("soil", ring, z=z + .10, color="#5f5040")
    cols = ["#7d8a5c", "#9aa77c", "#a85a4a", "#b09a55", "#6e7d58"]
    for i in range(int(L * W * 5)):
        t = (r.random() - .5) * L; s = (r.random() - .5) * W * .8
        px, py = x + ux * t + nx * s, y + uy * t + ny * s
        h = .10 + .14 * r.random()
        m.quad("light_green", (px - .05, py - .05, z + .10), (px + .05, py + .05, z + .10),
               (px + .015 + nx * .04, py + .015 + ny * .04, z + .10 + h), (px - .035 + nx * .04, py - .035 + ny * .04, z + .10 + h),
               color=r.choice(cols))


def _kiosk(m, S, x, y, ang):
    """the little pay-ATM kiosk beside the canopy entrance (the pumps themselves may
    not be modelled: the canopy is a mapped building and cell geometry must stay out
    of building footprints)"""
    if not S.free(x, y, 1.0): return
    z = float(ground(x, y))
    a = math.radians(ang)
    m.box("concrete", (x, y, z + 1.3), (2.2, 1.8, 2.6), rot=ang, color="#c9c5ba")
    m.box("flat", (x, y, z + 2.68), (2.5, 2.1, .16), rot=ang, color="#8f9494")
    # door + ATM recess on the road-facing side (wall p->q ordered to face -n)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    dx, dy = x - nx * .91, y - ny * .91
    w = Wall((dx - ux * 1.05, dy - uy * 1.05), (dx + ux * 1.05, dy + uy * 1.05), z, z + 2.6)
    m.panel("door", w, .3, .02, .9, 2.05, -.02, "#4c565c")
    m.panel("metal_dark", w, 1.5, .9, .45, .7, -.03, "#2e3236")


# ================================================================================
def build(cell, m, lod):
    if lod > 0: return                                     # far away: nothing to see
    S = _Site(cell)
    r = rng(cell, "cells")

    # ---- worn paths people actually take --------------------------------------
    # west row: from the plots' north end down between the houses to the garage co-op
    _strip(m, S, [(7622, 2700), (7623, 2688), (7622, 2676), (7621, 2669)], 1.4)
    _strip(m, S, [(7621, 2669), (7616, 2655), (7614, 2650), (7613, 2648)], 1.3)
    # east wedge: off the pavement, past the brick block, to garage 549
    _strip(m, S, [(7745, 2730), (7755, 2725), (7765, 2718), (7772, 2712)], 1.6)
    # short dirt drive from the road to garage 514's apron
    _strip(m, S, [(7768.5, 2615.8), (7769, 2611)], 3.0)

    # ---- concrete aprons in front of the garage doors --------------------------
    # w447926240 door wall faces east into its own yard (edge 2)
    _apron(m, S, (7611.9, 2635.7), (7611.1, 2639.2), (.975, .223), w=2.8)
    # w448051514 door wall faces the road (south, edge 1)
    _apron(m, S, (7765.2, 2616.8), (7771.3, 2617.5), (.104, -.995), w=2.6)
    # w448051549 door wall faces south (edge 1)
    _apron(m, S, (7772.5, 2704.3), (7777.3, 2705.3), (.207, -.978), w=2.6)

    # ---- the little kiosk beside the canopy entrance (pumps stay unmodelled: the
    # canopy is a mapped building and nothing may stand inside its footprint) ------
    _kiosk(m, S, 7758.5, 2752.0, 14.6)

    # ---- clothes lines in the yard gaps ----------------------------------------
    if S.free(7615, 2665.5): _clothesline(m, S, 7615, 2665.5, -40, L=7.6, cloths=3)
    if S.free(7614, 2608): _clothesline(m, S, 7614, 2608, -18, L=6.2, cloths=2)
    if S.free(7768, 2723): _clothesline(m, S, 7768, 2723, 18, L=6.2, cloths=3)

    # ---- flower beds: by the brick block, and in the north strip ----------------
    _flowerbed(m, S, 7741, 2696, 8, L=6.0, W=1.3)
    _flowerbed(m, S, 7625, 2786, -12, L=5.0, W=1.2, r=rng(cell, "bed2"))


def place(cell):
    S = _Site(cell)
    r = rng(cell, "cells-place")
    out = []

    def put(name, x, y, rot=0.0, sc=1.0, kinds=("yard", "grass", "path_paved", "pavement")):
        if not S.free(x, y, .4): return
        c = S.cls(x, y)
        if c not in kinds: return
        out.append(("furniture/" + name, x, y, S.z(x, y, c), rot, sc))

    # ---- benches under the poplars of the east wedge ---------------------------
    put("bench_iron", 7767, 2724, rot=137)
    put("bench_iron_flat", 7757.5, 2722, rot=20, kinds=("grass", "yard"))

    # ---- bins by the shops (the bus-stop bins come from the furniture module) ---
    put("bin_steel", 7655, 2678, rot=r.uniform(0, 360))     # AutoPro front
    put("bin_steel", 7664, 2635, rot=r.uniform(0, 360))     # restaurant front
    return iter(out)