"""c-2_02 (Ovcha Kupel South 2, west half): the old factory yard behind the workshops,
the 1990s house gardens along Goritsa.

What this cell adds on top of the shared modules:
  * worn gravel paths: from the yard to the river bank in the north-west, and a
    track between the workshop halls (the yards are paved, people cut corners);
  * clothes lines in three house gardens (two posts, two wires, a few sheets);
  * yard clutter: skip containers and bags by the hall doors, a bin by the
    Goritsa 15 entrance.
Nothing here stands in a traffic lane or inside a building: every candidate point
is filtered against the lanes, the building footprints and the cell box.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- named constants (m)
PATH_W = 1.3          # worn path width
PATH_DZ = 0.10        # gravel sits above the yard patches (.035-.06)
CL_L = 5.5            # clothes line length between posts
CL_H = 1.85           # post height
CLOTH = ["#b9bdbf", "#a8b0b8", "#b0a49a", "#9fb0a6", "#c2bcae"]

# worn paths: waypoints + width; clipped to grass/wood/yard/industrial/bare and
# cut away from roads, water and buildings at build time
PATHS = [
    ([(-2148, -1046), (-2154, -1036), (-2159, -1024), (-2162, -1012)], 1.4),
    ([(-2142, -1118), (-2134, -1102), (-2126, -1088), (-2120, -1076)], 1.2),
]
# clothes lines in the gardens: x, y, angle of the wire
CLINES = [(-2016, -1049, 15), (-2030, -1058, -25), (-2022, -1090, 0), (-2035, -1024, 80)]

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


# yard clutter: container by the hall doors, bags that did not fit (spots sit just
# outside the footprints, at the walls where the doors are)
PLACE = [("container", -2100.8, -1130.8, 25), ("container_green", -2149, -1047, -15),
         ("container", -2067.1, -1037.8, 80), ("trashbag", -2099.7, -1130.1, 0),
         ("trashbag", -2147.5, -1048.5, 40), ("trashbag", -2066.2, -1036.9, 0),
         ("bin_steel", -2102, -1166, 0)]


def place(cell):
    G = _G(cell)
    for name, x, y, rot in PLACE:
        if RO.in_lane(x, y, .3):                           # a spot at the lane edge is pushed clear, not dropped
            q = RO.push_out(x, y, .6)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        if G.free(x, y): yield "furniture/" + name, x, y, G.z(x, y), rot, 1.0