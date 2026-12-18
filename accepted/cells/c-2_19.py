"""Cell c-2_19: the southwest edge of the Agricultural Academy.

What a person who knows the place sees: a yard of one-storey farm warehouses behind a
cracked service road, a row of old workers' houses with a worn dirt path and a small
fenced plot, and the academy's own front yard - a paved apron to the faculty building
with flower beds, two benches and a flag pole. Nothing grand: the back of the
institution, not its face.

Geometry only, metres, z-up. lod0: worn paths, apron, beds, fence, hut. lod1: paths only.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng
from ks import roads as R

WORN_W = 1.7            # worn dirt path through the house row
SPUR_W = 1.2            # spur to a door
WORN_DZ = .09           # trodden path sits above the grass drape (GRASS_DZ .06)
APRON_DZ = .09          # paved apron in front of the faculty door
KERB_H = .12            # low kerb around the apron
FENCE_H = 1.05          # metal tube fence of the house plot
POST_R = .035
BED_R = 1.1             # flower bed radius

# the long worn path of the workers' row: from the residential road, past the
# south-east faces of the four houses, to the yard road junction
W1 = [(-2126, 2228), (-2138, 2230), (-2150, 2231), (-2159, 2234), (-2165, 2240),
      (-2170, 2248), (-2172, 2256), (-2170, 2266), (-2166, 2272), (-2163, 2276),
      (-2165, 2285), (-2160, 2289), (-2155, 2293), (-2149, 2296)]
SPURS = [
    ([(-2152, 2231), (-2154, 2234)], SPUR_W),        # w423701464 door
    ([(-2121.5, 2258.5), (-2124.5, 2259.5)], SPUR_W),  # w423701470 door, by the road
    ([(-2141, 2292), (-2140.5, 2294)], SPUR_W),      # warehouse w167325067 door
]
PATHS = [(W1, WORN_W)] + SPURS

# front plot of w423701464: tube fence 5 m out from its south-east face, gate in the middle
FENCE = ((-2173.8, 2246.7), (-2159.9, 2230.1), 3.0)
HUT = (-2130, 2268)                # transformer hut by the road junction
DORM_PATH = ([(-2176, 2204), (-2180, 2200.5)], SPUR_W)   # stub to the dorm's west door

# academy apron: a strip parallel to the faculty building's north-west face,
# 2..8 m out from it, 16 m long
_u = (0.754, 0.656)                # along the face, north-east
_n = (-0.656, 0.754)               # away from it, north-west
_c = (-2064.2, 2274.5)             # apron centre
APRON = Polygon([(_c[0] + u * _u[0] + v * _n[0], _c[1] + u * _u[1] + v * _n[1])
                 for u, v in ((-8, -3), (8, -3), (8, 3), (-8, 3))])
FLAG = (_c[0] - _n[0] * .8, _c[1] - _n[1] * .8)
BENCHES = [(_c[0] + 6 * _u[0], _c[1] + 6 * _u[1]), (_c[0] - 6 * _u[0], _c[1] - 6 * _u[1])]
BIN = (_c[0] + 2 * _u[0] - 2.5 * _n[0], _c[1] + 2 * _u[1] - 2.5 * _n[1])
BEDS = [(_c[0] + 5.5 * _u[0] + 1.5 * _n[0], _c[1] + 5.5 * _u[1] + 1.5 * _n[1]),
        (_c[0] - 5.5 * _u[0] - 1.5 * _n[0], _c[1] - 5.5 * _u[1] - 1.5 * _n[1])]


def _ribbon(m, pts, w, hs, color="#8d7a5e"):
    """Worn path, trimmed where it would run into a building."""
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


def _hut(m, x, y):
    z = ground(x, y)
    m.box("concrete", (x, y, z + .9), (1.7, 1.1, 1.8), color="#b3aea2")
    m.box("metal", (x, y, z + 1.86), (1.8, 1.2, .12), color="#6f7a76")
    m.box("metal_dark", (x + .86, y, z + 1.0), (.04, .5, .6), color="#3a3d40")


def _flag(m, x, y):
    z = ground(x, y)
    m.tube("metal", [(x, y, z), (x, y, z + 5.0)], .06, 6, color="#90959a")
    for i, col in enumerate(("#e8e6df", "#2a7d4f", "#b03a2e")):   # civilian tricolour
        m.quad("fabric", (x, y, z + 5.0 - i * .22), (x, y + .95, z + 5.0 - i * .22),
               (x, y + .95, z + 4.78 - i * .22), (x, y, z + 4.78 - i * .22), color=col)


def build(cell, m, lod):
    hs = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    for pts, w in PATHS:
        _ribbon(m, pts, w, hs)
    _ribbon(m, *DORM_PATH, hs, color="#94826a")
    if lod > 0: return                          # far away: paths only
    m.drape("paving_slab", APRON, dz=APRON_DZ, step=2.0, color="#c9c5bb")
    ring = list(APRON.exterior.coords)[:-1]
    m.sweep("kerb", [(-.07, .0), (.07, .0), (.07, KERB_H), (-.07, KERB_H)], ring,
            z=lambda xs, ys: ground(xs, ys) + .05, closed=True, caps=True, color="#a9a49a")
    for bx, by in BEDS: _bed(m, bx, by)
    _flag(m, *FLAG)
    _fence(m, *FENCE)
    _hut(m, *HUT)


def place(cell):
    """Parked cars by the yard road, benches and a bin on the academy apron,
    waste containers by the warehouses, four lamp posts."""
    r = rng(cell, "c2_19")
    road = [(-2208, 2365), (-2116, 2261)]        # yard service road
    u = np.array([road[1][0] - road[0][0], road[1][1] - road[0][1]], float); u /= np.linalg.norm(u)
    n = np.array([-u[1], u[0]])                  # right-hand normal
    if n[0] + n[1] > 0: n = -n                   # make sure it points to the house side
    ang = math.degrees(math.atan2(u[1], u[0]))
    for t, nm in ((.25, "punto"), (.45, "wagon"), (.70, "logan"), (.90, "ducato")):
        p = np.array(road[0]) + u * (np.linalg.norm(np.array(road[1]) - np.array(road[0])) * t)
        px, py = p + n * 3.2
        q = R.push_out(px, py, .8)
        if q: px, py = q
        yield f"vehicles/{nm}", round(px, 2), round(py, 2), round(ground(px, py) + .02, 2), round(ang + r.uniform(-3, 3), 1), 1.0
    # academy apron: two benches turned to the building, a bin
    for (bx, by) in BENCHES:
        yield "furniture/bench", round(bx, 2), round(by, 2), round(ground(bx, by) + APRON_DZ, 2), \
            round(math.degrees(math.atan2(2270.75 - by, -2060.95 - bx)), 1), 1.0
    yield "furniture/bin_steel", round(BIN[0], 2), round(BIN[1], 2), round(ground(*BIN) + APRON_DZ, 2), 0.0, 1.0
    # waste containers by the warehouses
    yield "furniture/container", -2144.0, 2296.0, round(ground(-2144, 2296) + .06, 2), round(ang + r.uniform(-4, 4), 1), 1.0
    yield "furniture/container_green", -2178.5, 2282.0, round(ground(-2178.5, 2282) + .06, 2), round(ang + r.uniform(-4, 4), 1), 1.0
    # lamp posts: residential road, yard road, gravel track
    for lx, ly in ((-2127, 2225), (-2116, 2249), (-2135.6, 2277.1), (-2095.3, 2283.1)):
        yield "lights/lamp_conc", lx, ly, round(ground(lx, ly) + .06, 2), round(r.uniform(0, 360), 1), 1.0