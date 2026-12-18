"""c03_09 - the depot edge: three service roads between the horse-training tracks,
a garage row, a shed and two houses in the grass.

Added: a gravel apron in front of the garage doors, worn paths from the service roads
to the house doors, clothes lines, one small fenced plot with a vegetable bed.
"""
import math
from shapely.geometry import Point, Polygon, LineString
from shapely.geometry import box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DZ = 0.10
PATH_W = 1.4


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


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- garage row: gravel apron along the door (south-east) side --------------
    # row centre-line (-1181.7,388.4)->(-1161.8,405.9), offset 4 m to the
    # south-east, kept inside the cell box + 2 m
    c1, c2 = (-1179.0, 385.4), (-1159.1, 402.9)
    apron = LineString([c1, c2]).buffer(2.0, resolution=4).intersection(sbox(-1198.0, 202.0, -1002.0, 401.8))
    if not apron.is_empty:
        m.drape("gravel", apron, dz=0.09, step=2.0)
    # ---- worn paths ------------------------------------------------------------
    # service road -> the fenced plot by house w392855193 (along its south side)
    _path(m, [(-1185.5, 372.5), (-1190.0, 371.5), (-1195.0, 370.5), (-1196.3, 368.0)], w=1.2)
    # service road -> house m61, then round its west side to the shed m34
    _path(m, [(-1070.0, 281.0), (-1071.5, 270.0), (-1072.5, 261.0)], w=1.2)
    _path(m, [(-1072.5, 261.0), (-1082.0, 256.0), (-1085.0, 243.0), (-1085.5, 237.0)], w=1.0)
    # ---- clothes lines ----------------------------------------------------------
    _clothesline(m, (-1199.0, 365.0), (-1196.8, 364.6), 2.0)     # in the plot by w392855193
    _clothesline(m, (-1070.5, 261.0), (-1066.0, 260.0), 2.0)     # north of m61, by the path end
    # ---- one small fenced plot with a bed, west of w392855193 --------------------
    _garden(m, [(-1199.8, 362.0), (-1196.2, 362.0), (-1196.2, 370.2), (-1199.8, 370.2)])
    bed = Polygon([(-1199.3, 362.8), (-1196.8, 362.8), (-1196.8, 369.4), (-1199.3, 369.4)])
    m.drape("soil", bed, dz=0.16, step=2.0)


def _clothesline(m, a, b, h):
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        d = math.dist(a, b)
        m.tube("metal_dark", [(x, y, z), (x + 0.25 * (b[0] - a[0]) / d, y + 0.25 * (b[1] - a[1]) / d, z + h)], 0.035, sides=5)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + h - 0.12)
    m.tube("metal_dark", [(a[0], a[1], za + h), mid, (b[0], b[1], zb + h)], 0.012, sides=4)


def _garden(m, ring):
    pts = _densify(list(ring) + [ring[0]], step=2.5)
    top = []
    for x, y in pts:
        z = ground(x, y)
        m.tube("wood", [(x, y, z - 0.1), (x, y, z + 0.95)], 0.045, sides=5)
        top.append((x, y, z + 0.85))
    for h in (0.0, -0.35):
        m.tube("metal_dark", [(x, y, z + h) for x, y, z in top], 0.01, sides=4)


_SURF = {}


def _z(cell, x, y):
    if cell not in _SURF:
        _SURF[cell] = surfaces(cell)
    S = _SURF[cell]
    for k in ("pavement", "path_paved", "steps"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def place(cell):
    # a bench south of the garage row, clear of the service road
    yield "furniture/bench", -1163.0, 378.5, _z(cell, -1163.0, 378.5), 30.0, 1.0