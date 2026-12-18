"""Cell c-1_19: house lane and forest path at the west edge of the district.

A dirt service lane runs north-south; old houses sit along it with worn dirt paths
to their doors, little fenced front plots, flower beds and a clothes line. Far to
the west a small office with a gravel apron; in the north-west corner the forest
path starts with a bench, a bin and an info board.

Geometry only, metres, z-up. lod0: worn paths, apron, beds, fences. lod1: paths only.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from ks import D, ground, rng

WORN_W = 1.6            # worn dirt path
SPUR_W = 1.2            # spur to a door
WORN_DZ = .09           # above the grass drape (GRASS_DZ .06)
APRON_DZ = .09          # gravel apron in front of the small office
FENCE_H = 1.05
POST_R = .035
BED_R = 1.1

# worn paths: from the dirt lane to the doors of the house clusters, and the
# path along the residential road at the east edge (between houses and road)
PATHS = [
    ([(-1866, 2240), (-1862.5, 2237), (-1858, 2235.4), (-1856.2, 2235.7)], WORN_W),   # lane -> w423702907 door
    ([(-1866.5, 2251.0), (-1864.8, 2250.2), (-1863.8, 2249.6)], SPUR_W),              # lane -> w423702886 west door
    ([(-1866, 2246), (-1856, 2245), (-1846, 2243), (-1844.5, 2242)], WORN_W),   # lane -> w423702918
    ([(-1803.5, 2248), (-1803.7, 2238), (-1803.7, 2228), (-1804.5, 2218), (-1806, 2208)], WORN_W),
    # ^ along the residential road, past w423702880 / w423702909
]

# front plots: tube fences with a gate gap
FENCES = [
    ((-1863.4, 2237.0), (-1863.4, 2243.0), 2.5),    # w423702907 front yard, by the lane
    ((-1819.7, 2205.5), (-1819.7, 2212.5), 2.5),    # plot fence, north of w423702913 (c-1_18)
]
CLOTHES = ((-1859.0, 2231.0), (-1854.5, 2231.0))    # line in the open yard south of w423702907
BEDS = [(-1847.0, 2243.0), (-1851.5, 2230.5)]       # between the houses / in the south yard
POLE_TOP = 2.2

# gravel apron hugging the south and south-east faces of the small office w167324672
APRON = Polygon([(-1988.9, 2264.8), (-1978.4, 2260.8), (-1964.4, 2271.2),
                 (-1966.0, 2273.1), (-1977.5, 2263.1), (-1988.0, 2267.1)])


def _ribbon(m, pts, w, hs, color="#8d7a5e"):
    out = []
    for p in pts:
        if any(h.buffer(-.4).contains(Point(p)) for h in hs): break
        out.append(p)
    if len(out) > 1:
        m.ribbon("soil", out, w, lambda xs, ys: ground(xs, ys) + WORN_DZ, color)


def _bed(m, cx, cy):
    r = BED_R
    ring = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    m.polygon("soil", ring, z=ground(cx, cy) + .085, color="#7d7261")
    m.sweep("kerb", [(-.06, .0), (.06, .0), (.06, .1), (-.06, .1)], ring,
            z=lambda xs, ys: ground(xs, ys) + .05, closed=True, caps=True, color="#a9a49a")
    r2 = rng(cx, cy, "bed")
    for i in range(7):                      # low shrubs, not flat discs: discs read as stains
        a = r2.uniform(0, 2 * math.pi); d = r2.uniform(0, r * .62)
        sx, sy = cx + d * math.cos(a), cy + d * math.sin(a)
        w = r2.uniform(.28, .5); h = r2.uniform(.25, .45)
        m.box("grass", (sx, sy, ground(sx, sy) + .085 + h / 2), (w, w * .9, h),
              rot=r2.uniform(0, 180), color=r2.choice(["#5d7a4a", "#6f8a52", "#7f9a5e", "#8a7a4a", "#93a08a"]))


def _fence(m, p, q, gap):
    a, b = np.array(p, float), np.array(q, float)
    L = np.linalg.norm(b - a); u = (b - a) / L
    ang = math.degrees(math.atan2(u[1], u[0]))
    g0, g1 = (L - gap) / 2, (L + gap) / 2
    for s0, s1 in ((0, g0), (g1, L)):
        if s1 - s0 < .4: continue
        c = a + u * (s0 + s1) / 2
        for zz in (.35, .7, FENCE_H - .05):
            m.box("metal_dark", (c[0], c[1], ground(*c) + zz), (s1 - s0, .03, .04), rot=ang, color="#79837c")
        n = max(2, int((s1 - s0) / 2.4) + 1)
        for i in range(n):
            pp = a + u * (s0 + (s1 - s0) * i / (n - 1))
            m.tube("metal_dark", [(pp[0], pp[1], ground(*pp)), (pp[0], pp[1], ground(*pp) + FENCE_H)],
                   POST_R, 5, color="#79837c")


def _clothes(m, p, q):
    za, zb = ground(*p), ground(*q)
    for pp, zz in ((p, za), (q, zb)):
        m.tube("metal_dark", [(pp[0], pp[1], zz), (pp[0], pp[1], zz + POLE_TOP)], .04, 5, color="#79837c")
    L = math.dist(p, q); ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    m.box("metal_dark", (mx, my, (za + zb) / 2 + POLE_TOP - .06), (L, .015, .015), rot=ang, color="#3a3d40")
    for t, w, h, col in ((.38, .7, 1.0, "#d8d3c8"), (.66, .5, .7, "#5c7f9b")):
        fx = p[0] + (q[0] - p[0]) * t; fy = p[1] + (q[1] - p[1]) * t
        fz = za + (zb - za) * t + POLE_TOP - .1
        m.quad("fabric", (fx - w / 2, fy, fz), (fx + w / 2, fy, fz),
               (fx + w / 2, fy, fz - h), (fx - w / 2, fy, fz - h), color=col)


def build(cell, m, lod):
    hs = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    for pts, w in PATHS:
        _ribbon(m, pts, w, hs)
    if lod > 0: return                          # far away: paths only
    m.drape("gravel", APRON, dz=APRON_DZ, step=2.0, color="#b5ad9e")
    for bx, by in BEDS: _bed(m, bx, by)
    for p, q, gap in FENCES: _fence(m, p, q, gap)
    _clothes(m, *CLOTHES)


def place(cell):
    """Two cars on the dirt lane, a bin by w423702907, a van at the office apron,
    the forest-path head with bench, bin and info board, three lamp posts."""
    r = rng(cell, "c1_19")
    for nm, x, y in (("vehicles/punto", -1870.5, 2250.0), ("vehicles/logan", -1872.4, 2238.7)):
        yield nm, x, y, round(ground(x, y) + .02, 2), round(168.7 + r.uniform(-4, 4), 1), 1.0
    yield "furniture/bin_steel", -1856.5, 2234.0, round(ground(-1856.5, 2234.0) + .02, 2), 0.0, 1.0
    yield "vehicles/ducato", -1979.0, 2259.5, round(ground(-1979, 2259.5) + .02, 2), round(20.0 + r.uniform(-5, 5), 1), 1.0
    # forest path head
    yield "furniture/bench", -1984.0, 2366.0, round(ground(-1984, 2366) + .06, 2), -146.0, 1.0
    yield "furniture/bin_steel", -1982.0, 2364.0, round(ground(-1982, 2364) + .06, 2), 0.0, 1.0
    yield "furniture/info_board", -1986.0, 2363.0, round(ground(-1986, 2363) + .06, 2), 130.0, 1.0
    # lamp posts: along the dirt lane and the residential road
    for lx, ly in ((-1871.5, 2246.0), (-1874.5, 2244.5), (-1802.5, 2240.0)):
        yield "lights/lamp_conc", lx, ly, round(ground(lx, ly) + .06, 2), round(r.uniform(0, 360), 1), 1.0