"""c22_-1: the Hladilnika street edge along Люба Величкова.
North-west side: a row of 2000s office blocks with a pavement and a line of parked cars; beyond it the
two sports pitches and the wood. South-east side: the warehouse yard (old asphalt loop road, worn
tracks, parked vans). Between them the unmarked crossing where people cut across to the pitches.
Everything generic (road, pavement, kerbs, fences, trees, lamps, containers) is built by the
shared modules; this file adds the worn paths, the parked cars and the benches at the pitches.
"""
import math
from shapely.geometry import LineString, Point
from ks import ground, surfaces
from ks import roads as R

ROAD_DIR = 33.3            # deg, Люба Величкова runs SW-NE


def _surf(cell):
    return surfaces(cell)


def _path(m, pts, width, mat="gravel", dz=0.09, color=None):
    """A worn track people actually take: a soft dirt/gravel strip laid over whatever
    the terrain put there (bare soil and dry-grass patches reach 5.5 cm)."""
    g = LineString(pts).buffer(width / 2.0, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2.0, color)


def build(cell, m, lod):
    if lod > 0:
        return                                     # far away the yard reads as bare ground anyway
    # ---- worn tracks: crossing -> pitches, crossing -> warehouse yard, office doors -> crossing
    _path(m, [(2726, -1698), (2700, -1682), (2672, -1664), (2652, -1650)], 2.2, "gravel", 0.09, "#d0cec8")
    _path(m, [(2652, -1650), (2630, -1638), (2612, -1630)], 1.6, "soil", 0.09, "#a0b8cc")
    _path(m, [(2740, -1686), (2758, -1700), (2776, -1716), (2786, -1732)], 2.2, "gravel", 0.09, "#d0cec8")
    _path(m, [(2786, -1732), (2796, -1739)], 1.6, "gravel", 0.09, "#c4c2bc")
    _path(m, [(2726, -1698), (2734, -1686), (2740, -1676)], 1.6, "gravel", 0.09, "#d0cec8")
    # ---- dirt track from the yard road to the little brick hut door
    _path(m, [(2756, -1756), (2757, -1766)], 1.4, "soil", 0.09, "#a0b8cc")


def place(cell):
    S = _surf(cell)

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
    # ---- cars parked along the office front, parallel to the kerb (positions verified off-lane)
    for x, y, n, rot in [(2603.7, -1758.1, "compact", -23.0),
                         (2638.4, -1750.5, "wagon", ROAD_DIR),
                         (2646.7, -1743.2, "hatch", ROAD_DIR),
                         (2655.0, -1735.8, "saloon", ROAD_DIR),
                         (2663.3, -1728.5, "logan", ROAD_DIR),
                         (2671.5, -1721.1, "tucson", ROAD_DIR),
                         (2723.3, -1659.7, "hatch", ROAD_DIR)]:
        f = free(x, y)
        if f:
            out.append(("vehicles/" + n, f[0], f[1], z_at(f[0], f[1]), rot, 1.0))
    # ---- vans and a car in the warehouse yard, parked along the old asphalt loop road
    for x, y, n in [(2748, -1747, "ducato"), (2740, -1760, "minivan"), (2770, -1786, "hatch")]:
        f = free(x, y)
        if f:
            out.append(("vehicles/" + n, f[0], f[1], z_at(f[0], f[1]), -32.0, 1.0))
    # ---- benches at the pitch edge, looking at the goals
    for x, y, rot in [(2654, -1646, 166), (2646, -1652, 166)]:
        out.append(("furniture/bench", x, y, z_at(x, y), rot, 1.0))
    return out