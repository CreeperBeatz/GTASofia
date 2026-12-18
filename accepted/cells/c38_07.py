"""Courtyard details for c38_07 (Geo Milev South, west cell).

Dense 1960s brick co-op blocks with shared courtyards, market-hall yards and a
few 1950s-60s villas on the north edge.  Added here, by hand from the map data:
  * worn dirt footpaths between the blocks (draped 7.5 cm above the grass and
    5.5 cm below the pavement, so nothing z-fights) with worn patches on top;
  * low wire fences and clotheslines with laundry in the villa gardens;
  * two flat-roofed garden sheds;
  * benches, bins and a bike rack in the courtyards.
place() mirrors gen/props/furniture.py: props sit on the surface they stand on
(+13 cm pavement, +6 cm grass, ...), never in a traffic lane, never inside a
building.  Every anchor below was verified against the lane and building
outlines of the region data.
"""
import math
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces

# ---------------------------------------------------------------- design tables

# worn footpaths: polyline points, width (m).  Courtyards of the south row,
# the east yard by the market, the middle blocks, the middle row, west footway.
PATHS = [
    ((5896, -191), (5899, -183), (5901, -173), 2.4),
    ((5931, -127), (5948, -126), (5962, -112), 2.2),
    ((5893, -92), (5918, -78), (5930, -84), 2.4),
    ((5905, -45), (5925, -40), 2.2),
    ((5816, -129), (5814, -123), 1.6),
]

# clotheslines: x, y, length, rot (deg).  West: inside the fenced villa garden.
# East: north yard, clear of the tertiary arterial that cuts it at x~5872.
CLOTHESLINES = [
    (5829, -17, 7, 15),
    (5880, -19, 5, 8),
]

# fences: corner polylines of the villa garden (2 m gate gap at x 5829-5831)
FENCES = [
    [(5822, -13.5), (5822, -20), (5829, -21.5)],
    [(5831, -22), (5837, -24), (5837, -13.5)],
]

# sheds: x, y, rot (deg)
SHEDS = [
    (5814, -126, 25),
    (5952, -124, 200),
]

# props: ("module/name", x, y, rot deg) - all off the path centre lines
FURNITURE = [
    ("furniture/bench", 5897.3, -182.3, 0),
    ("furniture/bench_iron", 5940, -178, 30),
    ("furniture/bench", 5930.9, -125.5, 20),
    ("furniture/bench", 5904.6, -43.4, 250),
    ("furniture/bench_iron", 5917.1, -76.4, 15),
    ("furniture/bin_steel", 5886, -126, 0),
    ("furniture/bin_steel", 5888, -95, 0),
    ("furniture/bin_steel", 5892, -75, 0),
    ("furniture/bin_steel", 5886, -22.5, 0),
    ("furniture/bike_rack", 5884, -128, 90),
]

# muted palette, chosen per cell from rng(cell, "details")
SHED_PLASTER = ["#b6ae9e", "#c2b8a6", "#aaa294", "#bcb2a2"]
SHED_CAP = "#6f6b62"
SHED_DOOR = "#5c4936"
POST_C = "#43464a"
FENCE_WIRE = "#4a4d50"
CL_WIRE = "#ded9cb"
CLOTH = ["#cfc9ba", "#b9c0c6", "#a8574e", "#7d8894", "#d8d2c2", "#8f9a8a"]
PATH_C = "#b3a68d"
PATCH_C = "#bfae94"

# surface classes and heights, mirroring gen/props/furniture.py
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


# ---------------------------------------------------------------- helpers

def _frame(x, y, rot):
    """local (u along, v across) -> world (x, y), rotated by rot degrees"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def f(u, v=0.0):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    return f


def _blob(p, rad, r, k=7):
    """irregular worn-patch outline around a point"""
    a0 = r.uniform(0, math.tau)
    ring = [(p[0] + rad * r.uniform(.72, 1.) * math.cos(a0 + i * math.tau / k),
             p[1] + rad * r.uniform(.72, 1.) * math.sin(a0 + i * math.tau / k))
            for i in range(k)]
    return shapely.Polygon(ring)


def _fence(m, corners):
    """low wire fence: thin sunken posts + two tube wires per run"""
    for a, b in zip(corners, corners[1:]):
        L = math.dist(a, b)
        if L < 1.2:
            continue
        n = max(1, round(L / 2.6))
        for i in range(n + 1):
            t = i / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            pz = ground(x, y)
            m.box("metal_dark", (x, y, pz + .47), (.05, .05, 1.14), color=POST_C)
        za, zb = ground(*a), ground(*b)
        for h in (.92, .5):
            m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)],
                   .012, 4, color=FENCE_WIRE)


def _clothesline(m, x, y, L, rot, r):
    """two posts, crossbar, two wires and a few pieces of laundry"""
    P = _frame(x, y, rot)
    u0, u1 = -L / 2, L / 2
    p0, p1 = P(u0), P(u1)
    z0, z1 = ground(*p0), ground(*p1)
    for p, pz in ((p0, z0), (p1, z1)):
        m.box("metal_dark", (p[0], p[1], pz + .825), (.06, .06, 1.65), color=POST_C)
    top = lambda pz: pz + 1.6
    m.tube("metal_dark", [(*p0, top(z0)), (*p1, top(z1))], .018, 4, color=POST_C)
    for h, col in ((1.42, CL_WIRE), (1.16, CL_WIRE)):
        za, zb = z0 + h, z1 + h
        m.tube("flat", [(*p0, za), (*p1, zb)], .011, 4, color=col)
    # laundry on the upper wire; bottoms stay >= ground + .5 m
    n = r.choice([2, 2, 3])
    for i in range(n):
        s = L * (i + 1) / (n + 1) + r.uniform(-.3, .3)
        s = min(max(s, u0 + .8), u1 - .8)
        w = r.uniform(.55, .85)
        ln = r.uniform(.7, .9)
        zw = z0 + (z1 - z0) * (s - u0) / L + 1.42   # upper-wire height at s
        zt = zw - .02                                # hang just below the wire
        zb = zt - ln
        a, b = P(s - w / 2), P(s + w / 2)
        m.quad("fabric", (*a, zb), (*b, zb), (*b, zt), (*a, zt), color=r.choice(CLOTH))


def _shed(m, x, y, rot, r):
    """flat-roofed garden shed: plaster prism + dark cap lip + door quad"""
    gz = ground(x, y)
    P = _frame(x, y, rot)
    w, d = 3.0, 2.2
    ring = [P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)]
    m.prism("plaster_rough", ring, gz - .15, gz + 2.3, color=r.choice(SHED_PLASTER))
    c = .08
    cap = [P(-(w / 2 + c), -(d / 2 + c)), P(w / 2 + c, -(d / 2 + c)),
           P(w / 2 + c, d / 2 + c), P(-(w / 2 + c), d / 2 + c)]
    m.prism("roof_bitumen", cap, gz + 2.3, gz + 2.58, color=SHED_CAP)
    o = d / 2 + .02                                   # door 2 cm off the wall
    a, b = P(.45, o), P(-.45, o)
    m.quad("door", (*a, gz + .02), (*b, gz + .02), (*b, gz + 2.), (*a, gz + 2.),
           color=SHED_DOOR)


# ---------------------------------------------------------------- cell API

def build(cell, m, lod):
    r = rng(cell, "details")
    step = 4 if lod == 0 else 8

    # worn footpaths + patches
    for *pts, w in PATHS:
        line = shapely.LineString(pts)
        m.drape("soil", line.buffer(w / 2, cap_style=1, resolution=6),
                dz=.075, step=step, color=PATH_C)
        if lod == 0:
            for _ in range(3):
                p = line.interpolate(r.uniform(.15, .85), normalized=True)
                m.drape("soil", _blob((p.x, p.y), r.uniform(.55, .95), r),
                        dz=.095, step=step, color=PATCH_C)

    if lod == 0:
        for corners in FENCES:
            _fence(m, corners)
        for x, y, L, rot in CLOTHESLINES:
            _clothesline(m, x, y, L, rot, r)
        for x, y, rot in SHEDS:
            _shed(m, x, y, rot, r)


def _site_z(cell):
    """mirror of furniture._Site.z: ground + surface-height offset"""
    sf = surfaces(cell)

    def z(x, y):
        pt = Point(x, y)
        cls = None
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                cls = k
                break
        if cls is None:
            for k, g in sf.items():
                if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                    cls = k
                    break
        return float(ground(x, y)) + _DZ.get(cls, 0.0)
    return z


def place(cell):
    z = _site_z(cell)
    for name, x, y, rot in FURNITURE:
        yield name, x, y, z(x, y), rot, 1.0