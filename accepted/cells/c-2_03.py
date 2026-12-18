"""c-2_03 (Ovcha Kupel South 2, the river side): Vladaiska river and its wooded bank,
the old village houses on Rachka and Naroden geroy streets.

What this cell adds on top of the shared modules:
  * worn gravel paths: from the zebra by the "Vladaiska reka" bus stop down to the
    river bank, and a garden lane along Rachka street;
  * clothes lines in four house gardens;
  * a bin by each bus stop, a bike rack at the east one, a bench at the river.
Every point is filtered against the traffic lanes, the building footprints and the
cell box, so nothing stands in the way of a car.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- named constants (m)
PATH_DZ = 0.10        # gravel above the grass/wood drapes (.06)
CL_L = 5.5            # clothes line length between posts
CL_H = 1.85           # post height
CLOTH = ["#b9bdbf", "#a8b0b8", "#b0a49a", "#9fb0a6", "#c2bcae"]

# worn paths: waypoints + width; clipped to grass/wood/yard/bare, cut from roads,
# water and buildings
PATHS = [
    ([(-2093, -863), (-2088, -866), (-2084, -871), (-2081, -877)], 1.3),   # stop to the river
    ([(-2186, -864), (-2184, -852), (-2183, -840), (-2181, -828), (-2178, -814)], 1.1),  # garden lane
]
# clothes lines in the gardens: x, y, angle of the wire
CLINES = [(-2182, -837, 0), (-2157, -808, 90), (-2140, -863, 90), (-2152, -884, 0)]

_KEEPC = ("grass", "wood", "yard", "industrial", "bare")
_CUTC = ("carriageway", "pavement", "water", "building", "tram_bed", "cycleway")


class _G:
    """cell ground helpers: is a spot free, and what z does it stand on"""
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.cb = cell_box(cell)
        self.hs = shapely.union_all([b.poly() for b in D.buildings
                                     if b.poly().intersects(self.cb.buffer(6))] or [shapely.Point(1e9, 1e9)])
        shapely.prepare(self.hs)
        self.inner = self.cb.buffer(-2.0)

    def free(self, x, y):
        p = Point(x, y)
        return self.inner.contains(p) and not RO.in_lane(x, y, .3) and not self.hs.contains(p)

    def z(self, x, y):
        p = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway", "steps"):
            g = self.sf.get(k)
            if g is not None and g.covers(p): return ground(x, y) + .13
        for k in ("grass", "wood", "playground", "flowerbed", "pitch"):
            g = self.sf.get(k)
            if g is not None and g.covers(p): return ground(x, y) + .06
        return ground(x, y)


def _clothesline(m, x, y, ang, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = ground(x, y)
    for s in (-1, 1):
        m.box("metal_dark", (x + s * ca * CL_L / 2, y + s * sa * CL_L / 2, z + CL_H / 2 - .1), (.08, .08, CL_H), color="#7a7a7a")
    for dz in (CL_H - .12, CL_H - .8):
        m.tube("metal", [(x - ca * CL_L / 2, y - sa * CL_L / 2, z + dz),
                         (x + ca * CL_L / 2, y + sa * CL_L / 2, z + dz)], .012, 4, color="#a9a9a9")
        if r.random() < .85:
            for _ in range(r.randrange(2, 4)):
                t = r.uniform(.12, .78)
                px = x - ca * CL_L / 2 + ca * CL_L * t
                py = y - sa * CL_L / 2 + sa * CL_L * t
                w, hh = r.uniform(.5, .85), r.uniform(.9, 1.2)
                m.quad("fabric", (px, py, z + dz), (px - sa * w, py + ca * w, z + dz),
                       (px - sa * w, py + ca * w, z + dz - hh), (px, py, z + dz - hh),
                       color=r.choice(CLOTH))


def build(cell, m, lod):
    if lod > 1: return
    G = _G(cell)
    keep = shapely.union_all([g for k, g in G.sf.items() if k in _KEEPC and g is not None and not g.is_empty])
    cut = shapely.union_all([g for k, g in G.sf.items() if k in _CUTC and g is not None and not g.is_empty])
    cut = cut.union(G.hs.buffer(.3))
    for pts, w in PATHS:
        p = LineString(pts).buffer(w / 2, cap_style=2).intersection(keep).difference(cut).intersection(G.cb)
        if p.is_empty or p.area < 1: continue
        m.drape("gravel", p, PATH_DZ, 2)
    if lod == 0:
        r = rng(cell, "lines")
        for x, y, ang in CLINES:
            if G.free(x, y): _clothesline(m, x, y, ang, r)


# bins by the two bus stops, bike rack at the east one, bench at the river: name, x, y, rot
PLACE = [("bin_steel", -2097.2, -866.8, 0), ("bin_steel", -2023.8, -923.4, 0),
         ("bike_rack", -2022.8, -922.6, 0), ("bench", -2088.0, -877.0, 45)]


def place(cell):
    G = _G(cell)
    for name, x, y, rot in PLACE:
        if RO.in_lane(x, y, .3):                           # a spot at the lane edge is pushed clear, not dropped
            q = RO.push_out(x, y, .6)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        if G.free(x, y): yield "furniture/" + name, x, y, G.z(x, y), rot, 1.0