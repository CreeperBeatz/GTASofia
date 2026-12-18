"""c23_-1: the back edge of Hladilnika - warehouse yards on gravel tracks, three small
houses on the south side of Люба Величкова with their yards and clothes lines, and two
construction sites (a hall going up at the east, a smaller one at the west).
Shared modules build the gravel roads, the fences and the trees; this file adds the worn
tracks to the house doors, the clothes lines, the cars and bins the yards really have.
"""
import math
from shapely.geometry import LineString, Point
from ks import ground, surfaces
from ks import roads as R

ROAD_DIR = 33.3            # deg, Люба Величкова runs SW-NE across the north corner
YARD_DIR = 53.0            # deg, the gravel yard road w30128539 runs NE from the sheds


def _path(m, pts, width, mat="gravel", dz=0.09, color=None):
    g = LineString(pts).buffer(width / 2.0, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2.0, color)


def _clothesline(m, p, q):
    """Two steel posts and a wire across a yard: what every house here has."""
    zp, zq = ground(*p), ground(*q)
    for (x, y), z in ((p, zp), (q, zq)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 1.8)], 0.035, 6)
    m.tube("metal_dark", [(p[0], p[1], zp + 1.72), (q[0], q[1], zq + 1.72)], 0.012, 4)


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- worn tracks from the yard roads to the three house doors (all verified off-lane)
    _path(m, [(2866, -1640.5), (2867.5, -1644.5)], 1.4, "gravel", 0.09, "#d0cec8")
    _path(m, [(2909, -1641), (2908.7, -1646.5)], 1.4, "gravel", 0.09, "#d0cec8")
    _path(m, [(2900, -1655), (2901, -1659)], 1.4, "gravel", 0.09, "#d0cec8")
    _path(m, [(2901.5, -1670.5), (2901.5, -1676)], 1.4, "gravel", 0.09, "#d0cec8")
    # ---- rut along the south face of the big shed, and a dirt track to the hut
    _path(m, [(2850, -1746), (2858, -1735.5), (2865, -1725)], 2.4, "gravel", 0.09, "#d0cec8")
    _path(m, [(2818, -1758), (2822, -1766)], 1.4, "soil", 0.09, "#a0b8cc")
    # ---- clothes lines in the house yards
    _clothesline(m, (2864, -1661), (2870, -1660.5))
    _clothesline(m, (2897, -1673), (2903, -1672.5))


def place(cell):
    S = surfaces(cell)

    def z_at(x, y):
        z = ground(x, y)
        for k in ("pavement", "path_paved", "steps"):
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
    # ---- cars: along the yard road, on the shed rut, at the tyre shop and in the house yards
    for x, y, n, rot in [(2852, -1716, "ducato", YARD_DIR), (2844, -1700, "wagon", YARD_DIR),
                         (2852, -1742, "hatch", 54.5), (2886, -1640, "saloon", -50.5),
                         (2890, -1636, "compact", -50.5), (2872, -1656, "logan", -55.0),
                         (2905, -1655, "saloon", YARD_DIR)]:
        f = free(x, y)
        if f:
            out.append(("vehicles/" + n, f[0], f[1], z_at(f[0], f[1]), rot, 1.0))
    for x, y in [(2826, -1728), (2818, -1732)]:
        out.append(("furniture/container", x, y, z_at(x, y), 113.0, 1.0))
    return out