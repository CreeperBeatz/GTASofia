"""c24_-1: the quiet end of the street. Most of the cell is the wood that reaches down
from the Krastova vada slope; at the south edge the gated SoHome Residential Park begins
(gate, barrier, bench and a small private playground are mapped), with one low box block,
a carport and an old house at the tree line. Shared modules draw the wood, the footways,
the gates and the bench; this file adds the dirt track people keep open through the trees,
the playground equipment inside the park, the parked cars and a clothes line by the house.
"""
import math
from shapely.geometry import LineString, Point
from ks import ground, surfaces
from ks import roads as R

PARK_DIR = 33.3            # deg, the service track in front of the park


def _path(m, pts, width, mat="soil", dz=0.09, color=None):
    g = LineString(pts).buffer(width / 2.0, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2.0, color)


def _clothesline(m, p, q):
    zp, zq = ground(*p), ground(*q)
    for (x, y), z in ((p, zp), (q, zq)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 1.8)], 0.035, 6)
    m.tube("metal_dark", [(p[0], p[1], zp + 1.72), (q[0], q[1], zq + 1.72)], 0.012, 4)


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- the track through the wood, from the park gate to the old house and on west
    _path(m, [(3096, -1762), (3082, -1750), (3064, -1742), (3048, -1736), (3030, -1734)], 1.4, "soil", 0.09, "#a0b8cc")
    _path(m, [(3057, -1712), (3057, -1722), (3057, -1732)], 1.2, "gravel", 0.09, "#d0cec8")
    # ---- clothes line in the yard of the old house at the tree line
    _clothesline(m, (3050, -1719), (3056, -1718))


def place(cell):
    S = surfaces(cell)

    def z_at(x, y):
        z = ground(x, y)
        for k in ("pavement", "path_paved", "steps", "playground"):
            g = S.get(k)
            if g is not None and g.contains(Point(x, y)):
                return z + 0.13
        return z

    def free(x, y):
        if R.in_lane(x, y, 0.2):
            q = R.push_out(x, y, 0.55)
            if q is None or math.dist(q, (x, y)) > 4:
                return None
            x, y = q
        return x, y

    out = []
    # ---- the private playground of the park gets its slide and swings
    out.append(("furniture/slide", 3052.0, -1793.0, z_at(3052, -1793), 120.0, 1.0))
    out.append(("furniture/swing", 3056.5, -1791.5, z_at(3056.5, -1791.5), 30.0, 1.0))
    # ---- cars of the park, parked along its paved edge
    for x, y, n in [(3066, -1770, "saloon"), (3074, -1766, "hatch"), (3083, -1762, "wagon")]:
        f = free(x, y)
        if f:
            out.append(("vehicles/" + n, f[0], f[1], z_at(f[0], f[1]), PARK_DIR, 1.0))
    out.append(("furniture/container", 3092.0, -1780.0, z_at(3092, -1780), 33.0, 1.0))
    return out
