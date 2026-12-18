"""Streets and courtyards of c-4_-5: the grass belt between the houses and
Манол Тодоров. Two worn dirt footpaths lead from the pavement north into the
grass, ending at a bench each; a picnic table and a bin serve the middle.
Sizes are metres, all placed off named constants; nothing stands in a lane."""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

# --- named sizes
WORN_DZ = 0.11          # worn soil over grass (.06) / yard (.035-.08), under pavement (.13)
PATH_W = 1.4            # nominal footpath width
STEP = 1.1              # sample spacing along a path
TIP = 0.55              # width factor at the worn-out ends
TINTS = ("#ffffff", "#f4efe8", "#e9e2d9", "#efeae2", "#e4ddd4")   # mottled worn soil

# paths: polyline from the street-side edge of the grass into the belt
P1 = [(-2516.0, -2492.0), (-2514.0, -2482.0), (-2511.0, -2470.0), (-2510.5, -2461.0)]
P2 = [(-2464.5, -2500.0), (-2461.0, -2488.0), (-2457.0, -2474.0), (-2456.0, -2461.0)]

# place(cell): name, x, y, rot_deg, scale, surface to stand on
ITEMS = [
    ("furniture/bench", -2510.5, -2460.0, 0.0),      # by P1's end, faces east over the grass
    ("furniture/bench", -2456.0, -2460.0, 180.0),    # by P2's end, faces west
    ("furniture/picnic_table", -2482.0, -2464.0, 20.0),
    ("furniture/bin_steel", -2519.0, -2492.0, 0.0),  # at P1's start
    ("furniture/bin_steel", -2466.0, -2501.0, 0.0),  # at P2's start
]

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "grass_dry": .06, "wood": .06,
       "yard": .06, "playground": .06, "pitch": .06, "flowerbed": .06}


def _resample(pts, step):
    g = LineString(pts)
    n = max(2, int(g.length / step) + 1)
    return [g.interpolate(g.length * i / (n - 1)) for i in range(n)]


def _worn_path(m, pts, width, r):
    """Quad strip of worn soil, ragged edges, tapering worn-out ends."""
    sm = _resample(pts, STEP)
    n = len(sm)
    prev = None
    for i, p in enumerate(sm):
        a, b = sm[max(0, i - 1)], sm[min(n - 1, i + 1)]
        t = np.array([b.x - a.x, b.y - a.y])
        t /= max(float(np.hypot(*t)), 1e-9)
        nrm = np.array([-t[1], t[0]])
        tip = TIP if i in (0, n - 1) else 1.0
        hw = width / 2 * tip * r.uniform(.82, 1.18)
        c = np.array([p.x, p.y]) + nrm * r.uniform(-.10, .10)
        z = float(ground(c[0], c[1])) + WORN_DZ
        L = (c[0] + nrm[0] * hw, c[1] + nrm[1] * hw, z)
        R = (c[0] - nrm[0] * hw, c[1] - nrm[1] * hw, z)
        if prev is not None:
            m.quad("soil", prev[0], prev[1], R, L, r.choice(TINTS))   # ccw from above: normal up
        prev = (L, R)


def build(cell, m, lod):
    r = rng(cell, "paths")
    for pts in (P1, P2):
        _worn_path(m, pts, PATH_W, r)
        # a worn pool where the path ends by the bench: people turn around here
        e = pts[-1]
        pool = Point(e).buffer(r.uniform(1.6, 2.2), resolution=10 if lod == 0 else 6)
        m.drape("soil", pool, WORN_DZ, 1.0 if lod == 0 else 3.0)
        # and where it meets the street, a trodden ellipse along the path
        s, s2 = pts[0], pts[1]
        ang = math.degrees(math.atan2(s2[1] - s[1], s2[0] - s[0]))
        pad = affinity.rotate(affinity.scale(Point(s).buffer(r.uniform(.8, 1.2), resolution=10), 1.7, .75),
                              ang, origin=(s[0], s[1]))
        m.drape("soil", pad, WORN_DZ, 1.0 if lod == 0 else 3.0)


def _z(cell, x, y):
    sf = surfaces(cell)
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


def place(cell):
    for name, x, y, rot in ITEMS:
        yield name, x, y, _z(cell, x, y), rot, 1.0