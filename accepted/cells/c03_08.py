"""c03_08 - the sports & equestrian complex at Хайдушко изворче 28 (Конна база Хан Аспарух),
streets Славия / Хайдушко изворче, south-west edge of Sofia.

What the generic modules leave empty here: the big dirt yards between the office blocks,
the hall and Славия street. Added: worn desire-lines of soil where people actually walk,
a gravel spread at the gates, benches and bike racks by the offices, a low concrete apron
at the hall door. Nothing invented: no landmarks, no brand signs.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DZ = 0.10          # worn path above the terrain (grass surface sits at +0.06)
PATH_W = 1.5


def _zfun(off=DZ):
    def f(xs, ys):
        return ground(xs, ys) + off
    return f


def _densify(pts, step=4.0):
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        for i in range(n):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    out.append(tuple(pts[-1]))
    return out


def _path(m, pts, w=PATH_W, off=DZ):
    m.ribbon("soil", _densify(pts), w, _zfun(off))


# ------------------------------------------------------------------ ground details
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    # ---- worn desire-lines across the yards ------------------------------------
    # junction of Славия and the service road -> between the two office blocks
    _path(m, [(-1116.0, 91.5), (-1110.0, 99.0), (-1104.0, 107.0), (-1101.0, 113.0)])
    # office block -> hall west side (the walk to the arena)
    _path(m, [(-1101.0, 113.0), (-1094.0, 118.0), (-1086.0, 122.0), (-1078.0, 124.0)])
    # service road spur -> office door (БСТ at 20.8 m along the south facade)
    _path(m, [(-1112.5, 100.0), (-1106.0, 106.0), (-1102.0, 112.0)], w=1.2)
    # around to the small service building m204 on the Хайдушко изворче road
    _path(m, [(-1041.0, 73.5), (-1036.0, 68.0), (-1032.0, 65.0)], w=1.2)
    # gate posts: gravel spread where the bars meet the asphalt
    for gx, gy in ((-1127.0, 106.0), (-1170.0, 138.0), (-1124.0, 111.0)):
        m.drape("gravel", Point(gx, gy).buffer(4.5, resolution=8), dz=0.09, step=2.0)
    # a kerbed concrete pad in front of the hall's west door
    pad = [(-1080.0, 118.0), (-1074.5, 116.0), (-1074.5, 128.0), (-1080.0, 130.0)]
    m.drape("concrete", _poly(pad), dz=0.10, step=2.0)


def _poly(pts):
    from shapely.geometry import Polygon
    return Polygon(pts)


# ------------------------------------------------------------------ props
_SURF = {}


def _cls(cell, x, y):
    if cell not in _SURF:
        _SURF[cell] = surfaces(cell)
    S = _SURF[cell]
    for k in ("pavement", "path_paved", "steps", "parking", "carriageway"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return k
    return "yard"


def _z(cell, x, y):
    c = _cls(cell, x, y)
    return ground(x, y) + (0.13 if c in ("pavement", "path_paved", "steps") else 0.06)


def place(cell):
    # benches by the offices, facing the walk between the blocks
    yield "furniture/bench_iron", -1103.5, 111.0, _z(cell, -1103.5, 111.0), 315.0, 1.0
    yield "furniture/bench_iron", -1087.5, 118.5, _z(cell, -1087.5, 118.5), 260.0, 1.0
    # bike racks at the office entrance
    yield "furniture/bike_rack", -1098.0, 106.0, _z(cell, -1098.0, 106.0), 40.0, 1.0
    # one bench where the walk meets the waste corner
    yield "furniture/bench", -1082.5, 57.0, _z(cell, -1082.5, 57.0), 200.0, 1.0