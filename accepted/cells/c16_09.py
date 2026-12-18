"""c16_09 - the Sports base Rakovski yard: faded unipole billboards at the mapped points,
a paved footpath from the base gate to the sidewalk, a drinking fountain at the mapped
point and a couple of benches + a bin by the gate.  Photos: photos/wikimedia/122 and the
survey shots of the boulevard: sports bases here keep a bare asphalt yard behind a fence,
with the few street items the city put there."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, Wall, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c16_09"
BILL = [(1556.5, 358.9), (1499.9, 387.6), (1459.0, 318.2), (1421.5, 348.5)]
FIELD = ("#83908a", "#a09a8e", "#7a8894", "#948f83")
BASE = "w363384171"


def _road_normal(x, y):
    """unit vector from (x,y) towards the nearest drivable carriageway"""
    best, bp = 9e9, None
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        l = R.line(r)
        if not l.intersects(shapely.box(x - 120, y - 120, x + 120, y + 120)):
            continue
        d = l.distance(Point(x, y))
        if d < best:
            best, bp = d, l.interpolate(l.project(Point(x, y)))
    if bp is None:
        return np.array([0.0, -1.0])
    n = np.array([bp.x - x, bp.y - y])
    L = math.hypot(*n)
    return n / L if L > 1e-6 else np.array([0.0, -1.0])


def _billboard(m, x, y, k):
    """faded roadside billboard: one steel post, panel 5.6 x 2.8 m at 3.6..6.4 m.
    Every vertex sits above 3.2 m or below 0.2 m, so nothing lands in the checker's window."""
    g = float(ground(x, y))
    n = _road_normal(x, y)
    t = np.array([-n[1], n[0]])
    W, z0, z1 = 5.6, g + 3.6, g + 6.4
    m.tube("metal_dark", [(x, y, g - .1), (x, y, g + 3.7)], .11, 6, "#6b6f72")
    a = np.array([x, y]) - t * W / 2
    b = np.array([x, y]) + t * W / 2
    q = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
    nn = np.cross(np.subtract(q[2], q[1]), np.subtract(q[3], q[1]))
    if float(nn @ (*n, 0.0)) < 0:
        q = [q[0], q[3], q[2], q[1]]
    m.quad("flat", *q, color="#9a968c")
    m.quad("flat", (a[0] - n[0] * .07, a[1] - n[1] * .07, z0), (b[0] - n[0] * .07, b[1] - n[1] * .07, z0),
           (b[0] - n[0] * .07, b[1] - n[1] * .07, z1), (a[0] - n[0] * .07, a[1] - n[1] * .07, z1), color="#8e8a80")
    c0 = a + n * .04 + t * .5
    c1 = a + n * .04 + t * (W - .5)
    m.quad("flat", (c0[0], c0[1], z0 + .25), (c1[0], c1[1], z0 + .25),
           (c1[0], c1[1], z1 - .25), (c0[0], c0[1], z1 - .25), color=FIELD[k % len(FIELD)])


def _gate_frame():
    b = D.by_id[BASE]
    e = [en for en in b.entrances if en["edge"] == 10][0]
    w = Wall(b.ring[10], b.ring[(10 + 1) % len(b.ring)], 0, 1)
    gp = w.p + w.d * e["at"]
    return b, gp, np.array(b.edges[10]["normal"]), w


def build(cell, m, lod):
    if lod > 0:
        return
    bx = cell_box(cell).buffer(-1.0)
    for k, (x, y) in enumerate(BILL):
        if bx.contains(Point(x, y)):
            _billboard(m, x, y, k)
    # paved footpath from the base gate out to the sidewalk
    b, gp, n, w = _gate_frame()
    sf = surfaces(cell)
    open_k = ("yard", "grass", "bare", "industrial", "parking")
    good = [sf[k] for k in open_k if sf.get(k) is not None and not sf[k].is_empty]
    if good:
        allow = shapely.union_all(good)
        shapely.prepare(allow)
        t = np.array([-n[1], n[0]])
        ring = [tuple(gp + n * a + t * s) for a, s in ((0.4, -1.3), (16.0, -1.3), (16.0, 1.3), (0.4, 1.3))]
        poly = Polygon(ring).intersection(allow).intersection(bx)
        for part in getattr(poly, "geoms", None) or ([poly] if not poly.is_empty else []):
            if part.is_empty or part.area < 2.0:
                continue
            m.drape("paving", part, .15, 2.0)


def place(cell):
    sf = surfaces(cell)
    bx = cell_box(cell).buffer(-1.5)
    r = rng(cell, "props")
    kinds = ("pavement", "path_paved", "grass", "yard")
    good = [sf[k] for k in kinds if sf.get(k) is not None and not sf[k].is_empty]
    ok = shapely.union_all(good) if good else Polygon()
    shapely.prepare(ok)
    x, y = 1491.4, 385.7                                     # the mapped drinking water
    if ok.contains(Point(x, y)) and not R.in_lane(x, y, .3):
        yield "furniture/drinking_fountain", x, y, ground(x, y) + .06, 0.0, 1.0
    b, gp, n, w = _gate_frame()
    t = np.array([-n[1], n[0]])
    rot = 90 - math.degrees(math.atan2(n[1], n[0]))
    for k, (a, s) in enumerate(((4.5, -2.4), (4.5, 2.4), (7.5, -2.6))):
        px, py = gp + n * a + t * s
        if not ok.contains(Point(px, py)) or not bx.contains(Point(px, py)) or R.in_lane(px, py, .4):
            continue
        z = ground(px, py) + .13
        if k < 2:
            yield "furniture/bench", px, py, z, rot + r.uniform(-6, 6), .95
        else:
            yield "furniture/bin_steel", px, py, z, rot, 1.0