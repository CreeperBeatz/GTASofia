"""Streets and courtyards of c-3_-5: the corner where Димитър Съсълов meets the
yard of the old apartment block at №6. A short worn footpath trod from the
pavement to the front door, and a bin for the walk past it. Sizes in metres."""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

# --- named sizes
WORN_DZ = 0.11          # worn soil over yard (.035-.08), under pavement (.13)
PATH_W = 1.6            # footpath width to the front door
STEP = 1.1              # sample spacing along a path
TINTS = ("#ffffff", "#f4efe8", "#e9e2d9", "#efeae2")   # mottled worn soil

# path: from the pavement edge across the yard to the door of w170844928
P1 = [(-2384.9, -2430.9), (-2383.0, -2432.0), (-2381.2, -2433.1)]

ITEMS = [
    ("furniture/bin_steel", -2385.5, -2432.5, 0.0),  # by the path, out of the door's way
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
        tip = 0.55 if i in (0, n - 1) else 1.0
        hw = width / 2 * tip * r.uniform(.82, 1.18)
        c = np.array([p.x, p.y]) + nrm * r.uniform(-.08, .08)
        z = float(ground(c[0], c[1])) + WORN_DZ
        L = (c[0] + nrm[0] * hw, c[1] + nrm[1] * hw, z)
        R = (c[0] - nrm[0] * hw, c[1] - nrm[1] * hw, z)
        if prev is not None:
            m.quad("soil", prev[0], prev[1], R, L, r.choice(TINTS))   # ccw from above: normal up
        prev = (L, R)


def build(cell, m, lod):
    r = rng(cell, "paths")
    _worn_path(m, P1, PATH_W, r)
    # worn patch before the door: people stop and scrape their shoes here
    e, e2 = P1[-1], P1[-2]
    ang = math.degrees(math.atan2(e[1] - e2[1], e[0] - e2[0]))
    pad = affinity.rotate(affinity.scale(Point(e).buffer(1.1, resolution=10), 1.5, .8),
                          ang, origin=(e[0], e[1]))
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