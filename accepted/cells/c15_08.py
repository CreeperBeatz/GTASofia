"""c15_08 - Стадион Раковски: the trackside dugouts, the east-gate forecourt and the
wall mural "What about us?" on the sports strip below.  The bowl itself (tiers, canopy,
tower, fence, gate) is the landmark r3892355; this file only adds what it does not draw.
Photos: photos/landmarks/r3892355_1..2 (dugouts = two low shelters, white frame, faded
teal / white panels, one brown roof, ~4.2 x 1.4 m, roof at 2.4 m, standing on the
track-side apron inside the chain-link fence)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from ks import D, Wall, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c15_08"
UAX = np.array([-0.247, 0.969])     # same bowl frame as the stadium landmark
VAX = np.array([0.969, 0.247])

DUG = ((-2.6, 35.8), (2.6, 35.8))   # dugout centres: along-axis offset, track-side apron
DUG_L, DUG_D, DUG_H, DUG_ROOF = 4.2, 1.35, 2.2, 2.42
PANEL = ("#41707d", "#c9c6bb")      # faded teal / old white
ROOF = ("#8f897c", "#6d5c47")
FRAME = "#d6d3c9"


def _frame():
    b = D.by_id["r3892355"]
    return b, np.array(b.holes[0]).mean(0)


def _wpt(C_h, s, t):
    return C_h + UAX * s + VAX * t


def _ccw(pts):
    return list(orient(Polygon(pts), 1.0).exterior.coords)[:-1]


def _dugout(m, C_h, s, t, k):
    """one dugout shelter: low front wall with an opening, side + back walls, roof slab"""
    ex, ey = UAX, VAX                       # ex along the pitch, ey towards the open stand
    c = _wpt(C_h, s, t)
    g = float(ground(*c))
    L, Dp = DUG_L, DUG_D
    pts = [(c[0] + ex[0] * a + ey[0] * b2, c[1] + ex[1] * a + ey[1] * b2)
           for a, b2 in ((-L / 2, -Dp / 2), (L / 2, -Dp / 2), (L / 2, Dp / 2), (-L / 2, Dp / 2))]
    ring = _ccw(pts)
    front = c - ey * (Dp / 2)               # the side facing the pitch
    m.polygon("concrete", ring, z=g + .05, color="#b5b0a5")           # apron slab
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if math.hypot(mid[0] - front[0], mid[1] - front[1]) < .5:     # front: opening in the middle
            d = (q[0] - p[0], q[1] - p[1])
            m.wall("plaster", Wall(p, (p[0] + d[0] * .3, p[1] + d[1] * .3), g + .05, g + 1.05), color=FRAME)
            m.wall("plaster", Wall((p[0] + d[0] * .7, p[1] + d[1] * .7), q, g + .05, g + 1.05), color=FRAME)
            a = (p[0] + d[0] * .3, p[1] + d[1] * .3)
            b = (p[0] + d[0] * .7, p[1] + d[1] * .7)
            m.quad("concrete", (*a, g + 1.05), (*b, g + 1.05), (b[0], b[1], g + 1.13), (a[0], a[1], g + 1.13),
                   color="#a8a49a")
        else:
            m.wall("plaster", Wall(p, q, g + .05, g + DUG_H), color=PANEL[k] if i == 2 else FRAME)
    rr = [(c[0] + ex[0] * a + ey[0] * b2, c[1] + ex[1] * a + ey[1] * b2)
          for a, b2 in ((-L / 2 - .14, -Dp / 2 - .14), (L / 2 + .14, -Dp / 2 - .14),
                        (L / 2 + .14, Dp / 2 + .14), (-L / 2 - .14, Dp / 2 + .14))]
    m.prism("metal_dark", _ccw(rr), g + DUG_H, g + DUG_ROOF, top=True, color=ROOF[k])


def _mural(m):
    """"What about us?": faded panels on the sports-strip wall at the mapped artwork point."""
    b = D.by_id["w449462299"]
    p = Point(1238.64, 198.08)
    ring = b.ring
    segs = [(i, shapely.LineString([ring[i], ring[(i + 1) % len(ring)]])) for i in range(len(ring))]
    i, gl = min(segs, key=lambda s: s[1].distance(p))
    proj = gl.interpolate(gl.project(p))
    gz = float(ground(proj.x, proj.y))
    w = Wall(ring[i], ring[(i + 1) % len(ring)], gz - .2, gz + 3.6)
    u = float(gl.project(p))
    wd = 6.5
    u0 = min(max(u - wd / 2, .25), w.L - wd - .25)
    m.panel("flat", w, u0, .35, wd, 2.9, .06, color="#5b7d8f")        # faded blue photo-mural field
    m.panel("flat", w, u0 + .6, .55, 2.1, 2.4, .10, color="#8d9391")  # one lighter figure block


def build(cell, m, lod):
    if lod > 0:
        return
    b, C_h = _frame()
    for k, (s, t) in enumerate(DUG):
        _dugout(m, C_h, s, t, k)
    _mural(m)
    # paved forecourt in front of the east gate (the landmark draws gate + name sign only)
    e = [en for en in b.entrances if en["edge"] == 2][0]
    w = Wall(b.ring[2], b.ring[3], 0, 1)
    gp = w.p + w.d * e["at"]
    n = np.array(b.edges[2]["normal"])
    bx = cell_box(cell).buffer(-1.0)
    ring = [tuple(gp + n * a + w.d * s2) for a, s2 in ((1.2, -3.6), (5.4, -3.6), (5.4, 3.6), (1.2, 3.6))]
    poly = Polygon(ring).intersection(bx)
    if not poly.is_empty and not R.in_lane(*poly.representative_point().coords[0], .2):
        m.drape("paving", poly, .15, 2.0)


def place(cell):
    b, C_h = _frame()
    e = [en for en in b.entrances if en["edge"] == 2][0]
    w = Wall(b.ring[2], b.ring[3], 0, 1)
    gp = w.p + w.d * e["at"]
    n = np.array(b.edges[2]["normal"])
    bx = cell_box(cell).buffer(-1.5)
    sf = surfaces(cell)
    kinds = ("pavement", "path_paved", "grass", "yard", "parking")
    good = [sf[k] for k in kinds if sf.get(k) is not None and not sf[k].is_empty]
    ok = shapely.union_all(good) if good else Polygon()
    shapely.prepare(ok)
    r = rng(cell, "gate")
    rot = 90 - math.degrees(math.atan2(n[1], n[0]))
    for k, (a, s2) in enumerate(((1.6, -2.6), (1.6, 2.6), (3.4, -2.9), (3.4, 2.9), (4.6, 0.0))):
        x, y = gp + n * a + w.d * s2
        if not bx.contains(Point(x, y)) or R.in_lane(x, y, .4) or not ok.contains(Point(x, y)):
            continue
        z = ground(x, y) + .15
        if k < 2:
            yield "furniture/bench", x, y, z, rot + r.uniform(-5, 5), .95
        elif k < 4:
            yield "furniture/bin_steel", x, y, z, rot, 1.0
        else:
            yield "furniture/bike_rack", x, y, z, rot + 90, 1.0