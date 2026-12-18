"""c57_-7 - the courtyard between the tower (Излак) and the 1961 block, the school yard strip,
and the РОССА warehouse front where the vans load. Worn paths from the stair doors to the passage,
a clothes line in the gap between tower and block, benches where people sit."""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

BX = D.cells["c57_-7"]["bounds"]

# ---- sizes (m)
CLOTH_H = 2.3          # clothes-line pole height
PATH_W = 1.1           # worn path width
PATH_DZ = 0.08         # above ground
VAN_ROT = -23.0        # parallel to the warehouse SW facade


def _surf_z(cell, x, y):
    """Standing height: +0.13 on pavement, +0.06 on grass/yard, +0.02 elsewhere."""
    z = ground(x, y)
    try:
        sf = surfaces(cell)
        p = shapely.Point(x, y)
        for k in ("pavement", "path_paved", "cycleway"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, p):
                return z + 0.13
    except Exception:
        pass
    return z + 0.06


def _path(m, pts):
    """A worn dirt path people actually take."""
    m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#8d8172")


def _clothes_line(m, p, q, r):
    """Two steel poles with three lines and a couple of hung cloths."""
    p = np.array(p, float); q = np.array(q, float)
    for a in (p, q):
        m.tube("metal", [(a[0], a[1], ground(*a)), (a[0], a[1], ground(*a) + CLOTH_H)], 0.025, 5, "#8f9498")
    for h, sag in ((2.2, 0.12), (1.95, 0.10), (1.7, 0.08)):
        mid = (p + q) / 2
        pts = [(p[0], p[1], ground(*p) + h), (mid[0], mid[1], ground(*mid) + h - sag), (q[0], q[1], ground(*q) + h)]
        m.tube("metal_dark", pts, 0.006, 3, "#5a5e60")
    # two cloths on the top line
    for t, col in ((0.35, "#b9c4cc"), (0.62, "#c9b8a0")):
        a = p + (q - p) * t
        w = 0.55
        d = (q - p) / np.linalg.norm(q - p) * w / 2
        zt = ground(*p) + 2.2 - 0.12 * math.sin(math.pi * t) - 0.05
        zb = zt - 0.75
        m.quad("fabric", (a[0] - d[0], a[1] - d[1], zt), (a[0] + d[0], a[1] + d[1], zt),
               (a[0] + d[0], a[1] + d[1], zb), (a[0] - d[0], a[1] - d[1], zb), color=col)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "yard")
    # worn path: tower west side, through the courtyard, to the passage east of the 1961 block
    _path(m, [(9640, -2975), (9648, -2962), (9655, -2957)])
    # short spur from the path to the passage between tower and block
    _path(m, [(9644, -2974), (9648, -2968)])
    # clothes line in the gap between the tower and the 1961 block
    _clothes_line(m, (9648, -2964), (9654, -2962), r)
    # school yard strip: a trodden line along the fenced edge
    _path(m, [(9768, -2806), (9777, -2807), (9786, -2807)])


def place(cell):
    B = [("furniture/bench_iron", 9655, -2957, -40, 1.0),   # courtyard end of the path, faces the tower
         ("furniture/bench", 9644, -2974, 130, 1.0),        # courtyard, by the spur
         ("furniture/bench", 9772, -2806, 0, 1.0),          # school strip
         ("furniture/bench", 9780, -2806, 0, 1.0),
         ("vehicles/ducato", 9698, -2889, VAN_ROT, 1.0),    # РОССА warehouse front, loading
         ("vehicles/minivan", 9702, -2891, VAN_ROT, 1.0),
         ("furniture/container", 9706, -2892, VAN_ROT, 1.0)]
    for n, x, y, rot, sc in B:
        if R.in_lane(x, y):
            xy = R.push_out(x, y)
            if xy is None:
                continue
            x, y = xy
        yield n, x, y, _surf_z(cell, x, y), rot, sc