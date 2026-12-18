"""c04_-1 - Buxton south, east half: the flats by Ivan Susani, the military fence to
the north and the power substation at the west edge. Added here: concrete wheel
stops in the parking lots, a fenced substation yard with a transformer, and a few
benches on the grass. Sizes in metres; everything is draped on the terrain."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c04_-1"

BAY_W = 2.5                # parking bay width, like ground/areas
STOP = (1.7, .28, .14)     # wheel stop length, width, height
SUBSTATION = "w1238087886"  # the power=substation loop at the west edge
BENCH = ((-870.0, -1730.0, 35), (-960.0, -1770.0, 160), (-830.0, -1765.0, 280), (-905.5, -1697.5, 90))


def _parts(g):
    return [] if g is None or g.is_empty else list(getattr(g, "geoms", [g]))


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    for g in _parts(sf.get("parking")):
        if g.area > 120: _stops(m, g)
    _substation(m, rng(cell, "sub"))


# ---------------------------------------------------------------- parking wheel stops
def _stops(m, g):
    ring = list(g.exterior.coords)
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    if a < 0: ring = ring[::-1]
    edges = [(np.array(ring[i]), np.array(ring[i + 1])) for i in range(len(ring) - 1)]
    edges = [e for e in edges if float(np.hypot(*(e[1] - e[0]))) >= 5.3]
    if not edges: return
    p, q = max(edges, key=lambda e: float(np.hypot(*(e[1] - e[0]))))
    d = q - p
    L = float(np.hypot(*d))
    d = d / L
    n = np.array([-d[1], d[0]])                       # left of travel = inward for a CCW ring
    if not g.contains(Point(*(p + d * L / 2 + n * 4.6))): n = -n
    ang = math.degrees(math.atan2(d[1], d[0]))
    for k in range(int(L // BAY_W)):
        c = p + d * (k * BAY_W + BAY_W / 2) + n * 4.55
        if not g.contains(Point(c)): continue
        z = float(ground(c[0], c[1]))
        m.box("concrete", (c[0], c[1], z + STOP[2] / 2 - .03), (STOP[0], STOP[1], STOP[2]), ang, "#a5a199", bottom=False)


# ---------------------------------------------------------------- substation yard
def _substation(m, r):
    loop = None
    for l in D.in_cell("lines", CELL):
        if l.get("id") == SUBSTATION:
            loop = [tuple(p) for p in l["pts"]]
            break
    if not loop or len(loop) < 4: return
    g = Polygon(loop)
    if g.area < 8: return
    m.drape("gravel", g, .06, 2.0)
    # fence: posts and three rails, edges that stay out of the lanes
    pts = loop[:-1] if math.dist(loop[0], loop[-1]) < .01 else loop
    runs, run = [], []
    cs = list(LineString(pts + [pts[0]]).coords)
    for a, b in zip(cs[:-1], cs[1:]):
        a, b = np.array(a), np.array(b)
        Ln = float(np.hypot(*(b - a)))
        k = max(1, int(Ln // 2.0))
        for t in range(k + 1):
            p = a + (b - a) * t / k
            if R.in_lane(p[0], p[1], .4):
                if len(run) > 1: runs.append(run)
                run = []
            else: run.append(p)
        if len(run) > 1: runs.append(run)
    for run in runs:
        run = [p for i, p in enumerate(run) if i == 0 or math.dist(p, run[i - 1]) > .05]
        if len(run) < 2: continue
        for p in run:
            zg = float(ground(*p))
            m.tube("metal_dark", [(p[0], p[1], zg - .05), (p[0], p[1], zg + 1.95)], .035, sides=6, color="#565c62")
        for h in (.55, 1.15, 1.75):
            m.tube("metal_dark", [(p[0], p[1], float(ground(*p)) + h) for p in run], .022, sides=5, color="#565c62")
    # transformer on its pad, a little turned to follow the loop
    cx, cy = g.centroid.x, g.centroid.y
    z = float(ground(cx, cy))
    ang = math.degrees(math.atan2(*(np.array(cs[1]) - np.array(cs[0]))[::-1]))
    m.box("concrete", (cx, cy, z + .08), (2.6, 1.9, .22), ang, "#a8a49b")
    m.box("metal", (cx, cy, z + .2 + .8), (2.0, 1.35, 1.6), ang, "#8d949a")
    for s in (-1., 1.):
        u, v = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        m.box("metal", (cx - v * s * .85, cy + u * s * .85, z + .95), (.9, .5, 1.15), ang, "#7f868c")
    for t in (-.5, 0., .5):
        u, v = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        m.tube("flat", [(cx + u * t, cy + v * t, z + 1.8), (cx + u * t, cy + v * t, z + 2.15)], .05, sides=6, color="#6d7377")


# ---------------------------------------------------------------- placed props
def place(cell):
    r = rng(cell, "c04p")
    bld = [Polygon(b["ring"]).buffer(-.2) for b in D.in_cell("buildings", cell)]
    for x, y, rot in BENCH:
        if R.in_lane(x, y, .35) or any(b.contains(Point(x, y)) for b in bld): continue
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + .06, rot, .92 + .16 * r.random()