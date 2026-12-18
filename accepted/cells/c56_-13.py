"""c56_-13: workshop / warehouse yard with a row of village houses at the west edge.
Worn dirt paths between the sheds and the houses, wire garden fences, clothes lines,
weedy patches, a couple of parked work cars and waste containers."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied, this file stands alone)
def _resample(pts, step):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b); n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n; P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return P

def _gz(pts):
    return ground(np.asarray([p[0] for p in pts], float), np.asarray([p[1] for p in pts], float))

def path(m, pts, w=1.4, color="#8d7c63", dz=.02, mat="soil", lod=0):
    """Worn dirt footway: people's shortcut across a yard."""
    if lod > 1: return
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=1), dz, 2.0, color=color)

def patch(m, cx, cy, rx, ry, rot=0., mat="grass_dry", color=None, dz=.03, seed=0, lod=0):
    """One irregular weed / dry-grass patch."""
    if lod > 1: return
    r = rng(seed, "patch"); pts = []
    for i in range(9):
        a = 2 * math.pi * i / 9; k = r.uniform(.72, 1.3)
        u, v = math.cos(a) * rx * k, math.sin(a) * ry * k
        pts.append((cx + u * math.cos(rot) - v * math.sin(rot), cy + u * math.sin(rot) + v * math.cos(rot)))
    m.drape(mat, Polygon(pts), dz, 2.0, color=color)

def fence(m, pts, h=1.5, kind="wire", color="#7d8388", gap=2.6, lod=0):
    """Concrete posts + rails (wire) or + sheet panels. Posts stand 5 cm in the ground."""
    if lod > 0: return
    P = _resample(list(pts), gap)
    z = _gz(P)
    for (x, y), zz in zip(P, z):
        m.box("concrete", (x, y, zz + h / 2 - .08), (.1, .1, h + .16), color="#b2aea5", bottom=False)
    if kind == "sheet":
        for (x1, y1), (x2, y2), z1, z2 in zip(P[:-1], P[1:], z[:-1], z[1:]):
            m.quad("metal", (x1, y1, z1), (x2, y2, z2), (x2, y2, z2 + h), (x1, y1, z1 + h), color)
            m.quad("metal", (x2, y2, z2 + h), (x2, y2, z2), (x1, y1, z1), (x1, y1, z1 + h), color)
    else:
        rails = (.45, .95, 1.4) if kind == "tube" else (.5, .9, 1.3)
        rad = .03 if kind == "tube" else .012
        for rv in rails:
            for (x1, y1), (x2, y2), z1, z2 in zip(P[:-1], P[1:], z[:-1], z[1:]):
                m.tube("metal_dark", [(x1, y1, z1 + rv), (x2, y2, z2 + rv)], rad, 4, color=color)

def clothesline(m, a, b, h=1.35, lod=0):
    if lod > 0: return
    za, zb = ground(*a), ground(*b)
    for (x, y), zz in ((a, za), (b, zb)):
        m.box("wood", (x, y, zz + h / 2), (.07, .07, h), color="#8b765e", bottom=False)
    for rv in (h - .02, h - .28):
        m.tube("metal_dark", [(a[0], a[1], za + rv), (b[0], b[1], zb + rv)], .008, 3, "#33363a")

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    r = rng(cell, "detail")

    # ---- worn paths: house row to the yard, hall's north side to the road,
    #      substation to the road, across the east yard
    path(m, [(9424, -4152), (9432, -4152), (9440, -4152), (9444, -4154), (9448, -4156)], lod=lod)
    path(m, [(9449, -4085), (9449, -4070), (9449, -4055), (9449, -4045)], lod=lod)
    path(m, [(9500, -4045), (9502, -4038), (9503, -4031)], lod=lod)
    path(m, [(9522, -4086), (9528, -4062), (9538, -4042), (9546, -4030), (9552, -4022)], lod=lod)

    # ---- wire fence around the little house at the south road
    fence(m, [(9556, -4027), (9556, -4037), (9566, -4040), (9569, -4030), (9566, -4025), (9558, -4024), (9556, -4027)], lod=lod)

    # ---- clothes lines in the house row and by the south house
    clothesline(m, (9424, -4152), (9429, -4150), lod=lod)
    clothesline(m, (9426, -4156), (9431, -4155), lod=lod)
    clothesline(m, (9552, -4031), (9555, -4030), lod=lod)

    # ---- weeds and dry grass where the yard meets the houses
    for i, (x, y, rx, ry) in enumerate([(9404, -4152, 3, 3), (9410, -4166, 3, 2.2), (9420, -4135, 3.5, 2.5),
                                        (9445, -4060, 4, 3), (9492, -4040, 3, 2), (9552, -4022, 3, 2),
                                        (9505, -4150, 4, 3), (9470, -4100, 3, 2.4)]):
        patch(m, x, y, rx, ry, r.uniform(0, 3), seed=(x, y), lod=lod)
    # gravel spread by the workshop doors
    patch(m, 9500, -4152, 5, 3.5, .6, mat="gravel", color="#a3988a", dz=.02, seed=11, lod=lod)
    patch(m, 9436, -4166, 4, 3, .3, mat="gravel", color="#a3988a", dz=.02, seed=12, lod=lod)

def place(cell):
    built = [Polygon(b.ring, b.holes or []) for b in D.buildings if b.cell in ("c56_-13", "c56_-14", "c57_-13")]
    def ok(x, y, r=.5):
        if R.in_lane(x, y, r): return False
        p = Point(x, y)
        return not any(g.contains(p) for g in built)
    out = []
    def add(n, x, y, rot, z=None, s=1.0):
        if not ok(x, y): return
        out.append((n, x, y, (ground(x, y) if z is None else z) + .02, rot, s))
    # work cars and a van by the halls and the houses
    add("vehicles/ducato", 9437, -4164, 130)
    add("vehicles/hatch", 9443, -4157, 130)
    add("vehicles/wagon", 9410, -4161, 40)
    add("vehicles/compact", 9436, -4150, 40)
    add("vehicles/punto", 9497, -4046, 20)
    add("vehicles/logan", 9552, -4022, 65)
    # waste containers by the big hall, cabinet by the substation
    add("furniture/container", 9470, -4180, 45)
    add("furniture/container_green", 9460, -4182, 45)
    add("furniture/cabinet", 9489, -4044, 20)
    add("furniture/bin_steel", 9520, -4094, 0)
    return out