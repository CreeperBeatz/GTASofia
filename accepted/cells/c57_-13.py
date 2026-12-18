"""c57_-13: warehouse yard on the old Samokovsko shose, a row of sheds, and the village
street Obreshta at the east. Worn paths through the yard, a fenced substation, clothes
lines and small gardens in the village, parked cars along the footway."""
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
    if lod > 1: return
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=1), dz, 2.0, color=color)

def patch(m, cx, cy, rx, ry, rot=0., mat="grass_dry", color=None, dz=.03, seed=0, lod=0):
    if lod > 1: return
    r = rng(seed, "patch"); pts = []
    for i in range(9):
        a = 2 * math.pi * i / 9; k = r.uniform(.72, 1.3)
        u, v = math.cos(a) * rx * k, math.sin(a) * ry * k
        pts.append((cx + u * math.cos(rot) - v * math.sin(rot), cy + u * math.sin(rot) + v * math.cos(rot)))
    m.drape(mat, Polygon(pts), dz, 2.0, color=color)

def fence(m, pts, h=1.5, kind="wire", color="#7d8388", gap=2.6, lod=0):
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

    # ---- worn paths: courtyard behind the big warehouse, between the sheds,
    #      warehouse-south spur, street into the village garden
    path(m, [(9631, -4137), (9630, -4134), (9626, -4122)], lod=lod)
    path(m, [(9644, -4104), (9644, -4114), (9640, -4124)], lod=lod)
    path(m, [(9648, -4183), (9652, -4181), (9658, -4180)], lod=lod)
    path(m, [(9652, -4060), (9646, -4070), (9640, -4080)], lod=lod)
    path(m, [(9757, -4159), (9761, -4159), (9766, -4158), (9768.5, -4158)], lod=lod)

    # ---- fenced substation yard (w463538085), U-shaped, open to the north-east
    fence(m, [(9639, -4050), (9639, -4071), (9672, -4071), (9672, -4054)], h=1.7, kind="tube", lod=lod)
    # ---- low garden fence + clothes lines in the village (Obreshta)
    fence(m, [(9769, -4163), (9778, -4163), (9778, -4154), (9769, -4154)], h=1.0, lod=lod)
    clothesline(m, (9770, -4161), (9776, -4160), lod=lod)
    clothesline(m, (9770, -4160), (9776, -4158), lod=lod)
    clothesline(m, (9762, -4152), (9766, -4146), lod=lod)
    patch(m, 9752, -4166, 2.2, 1.6, .4, mat="soil", color="#8d7a5e", dz=.02, seed=21, lod=lod)

    # ---- weeds / dry grass at the yard edges, gravel aprons at the doors
    for i, (x, y, rx, ry) in enumerate([(9620, -4180, 3.5, 2.5), (9695, -4125, 4, 3),
                                        (9690, -4132, 3.5, 2.5), (9752, -4130, 3, 2.2),
                                        (9640, -4060, 3, 2), (9605, -4078, 3, 2.2),
                                        (9784, -4148, 3, 2), (9616, -4042, 3, 2),
                                        (9660, -4020, 3.5, 2.5)]):
        patch(m, x, y, rx, ry, r.uniform(0, 3), seed=(x, y), lod=lod)
    patch(m, 9686, -4134, 5, 3, .5, mat="gravel", color="#a3988a", dz=.02, seed=31, lod=lod)
    patch(m, 9710, -4148, 4.5, 3, .8, mat="gravel", color="#a3988a", dz=.02, seed=32, lod=lod)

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
    # village: cars along the footway, one in each garden
    add("vehicles/compact", 9763, -4137, 25)
    add("vehicles/hatch", 9764, -4133, 25)
    add("vehicles/logan", 9750, -4188, 60)
    add("vehicles/vaz", 9779, -4160, 90)
    # warehouse yard: work vans and a car at the doors
    add("vehicles/ducato", 9646, -4172, 15)
    add("vehicles/minivan", 9652, -4166, 15)
    add("vehicles/ducato", 9712, -4146, 55)
    add("vehicles/saloon", 9684, -4160, 55)
    add("vehicles/hatch5", 9641, -4110, 0)
    add("vehicles/punto", 9633, -4078, 45)
    # furniture
    add("furniture/container", 9650, -4162, 15)
    add("furniture/container_green", 9690, -4130, 55)
    add("furniture/cabinet", 9660, -4076, 90)
    add("furniture/picnic_table", 9773, -4158, 20)
    add("furniture/bench_iron", 9775, -4157, 160)
    add("furniture/bin_steel", 9764, -4152, 0)
    return out