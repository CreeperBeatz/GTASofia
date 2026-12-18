"""Streets and courtyards of c-2_-5: the strip of grass between Майска роза and
the sports pitch to its north. Two worn dirt footpaths cross the strip from the
pavement to the pitch; benches look at the pitch from the strip, one from the
east side. Nothing stands in a lane; sizes in metres, off named constants."""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

# --- named sizes
WORN_DZ = 0.11          # worn soil over grass (.06), under pavement (.13)
PATH_W = 1.5            # footpath width
STEP = 1.1              # sample spacing along a path
TIP = 0.55              # width factor at the worn-out ends
TINTS = ("#ffffff", "#f4efe8", "#e9e2d9", "#efeae2", "#e4ddd4")   # mottled worn soil

# paths: from the grass edge behind the pavement to just short of the pitch,
# routed around the tree trunks at (-2120.9,-2478) and (-2083.6,-2476.5)
P1 = [(-2114.5, -2485.3), (-2117.5, -2480.0), (-2120.5, -2473.5)]
P2 = [(-2090.0, -2494.7), (-2087.0, -2485.0), (-2084.5, -2473.5)]

# place(cell): name, x, y, rot_deg (prop faces +x at rot 0)
ITEMS = [
    ("furniture/bench", -2108.0, -2481.0, 90.0),     # looks north at the pitch
    ("furniture/bench_iron", -2094.0, -2484.0, 90.0),
    ("furniture/bench", -2069.0, -2465.0, 180.0),    # east of the pitch, looks west
    ("furniture/bin_steel", -2113.0, -2483.0, 0.0),  # by P1
    ("furniture/bin_steel", -2058.0, -2483.0, 0.0),  # east end of the strip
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
        # worn pool at the pitch end, where players gather to watch
        e = pts[-1]
        pool = Point(e).buffer(r.uniform(1.5, 2.0), resolution=10 if lod == 0 else 6)
        m.drape("soil", pool, WORN_DZ, 1.0 if lod == 0 else 3.0)
        # trodden apron where the path leaves the pavement: an ellipse along the path
        s, s2 = pts[0], pts[1]
        ang = math.degrees(math.atan2(s2[1] - s[1], s2[0] - s[0]))
        pad = affinity.rotate(affinity.scale(Point(s).buffer(r.uniform(.8, 1.1), resolution=10), 1.7, .75),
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