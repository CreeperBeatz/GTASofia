"""c56_-14: the industrial park on the old Samokovsko shose - three big warehouses, a
store at the road junction and a row of small sheds. Worn paths through the yard,
a paved car park with bays and bollards in front of the store, sheet fences between
the plots, weeds at the edges."""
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

def pad(m, pts, mat="paving_slab", color=None, dz=.04, lod=0):
    if lod > 1: return
    m.drape(mat, Polygon(pts), dz, 2.0, color=color)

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

def bays(m, pts, lod=0):
    """Painted parking bay lines: pts = pairs of bay-end points."""
    if lod > 0: return
    for a, b in pts:
        ln = LineString([a, b]); g = ln.buffer(.06, cap_style=2)
        m.drape("marking", g, .03, 2.0, color="#c9c7bd")

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    r = rng(cell, "detail")

    # ---- car park in front of the store (west side, by the road junction)
    pad(m, [(9546, -4318), (9564, -4316), (9564, -4300), (9546, -4302)], color="#9b978d", lod=lod)
    bays(m, [((9548, -4316.5), (9548, -4302.5)), ((9552, -4316), (9552, -4302)),
             ((9556, -4315.5), (9556, -4301.5)), ((9560, -4315), (9560, -4301))], lod=lod)
    path(m, [(9546, -4310), (9538, -4314), (9532, -4316)], lod=lod)

    # ---- worn paths through the yard: east corridor of the big hall, south shed, west hall
    path(m, [(9508, -4300), (9503, -4285), (9497, -4268), (9490, -4250), (9486, -4232), (9484, -4218)], lod=lod)
    path(m, [(9450, -4386), (9460, -4378), (9470, -4368), (9482, -4360)], lod=lod)
    path(m, [(9534, -4326), (9538, -4321), (9540, -4317)], lod=lod)
    path(m, [(9545, -4276), (9530, -4279), (9518, -4277)], lod=lod)

    # ---- sheet fence between the big hall and the east warehouse plot
    fence(m, [(9512, -4276), (9516, -4262), (9520, -4248)], h=2.2, kind="sheet", color="#8d8578", lod=lod)

    # ---- weeds / dry grass at the yard edges, gravel at the doors
    for i, (x, y, rx, ry) in enumerate([(9470, -4300, 4, 3), (9490, -4330, 3.5, 2.5), (9520, -4290, 4, 3),
                                        (9550, -4260, 3.5, 2.5), (9470, -4240, 3, 2.2), (9500, -4210, 3, 2),
                                        (9460, -4360, 3.5, 2.5), (9480, -4390, 3, 2), (9560, -4330, 3, 2.2),
                                        (9440, -4260, 3.5, 2.5), (9530, -4204, 3, 2), (9580, -4290, 3, 2)]):
        patch(m, x, y, rx, ry, r.uniform(0, 3), seed=(x, y), lod=lod)
    patch(m, 9505, -4320, 5, 3, .6, mat="gravel", color="#a3988a", dz=.02, seed=41, lod=lod)
    patch(m, 9530, -4230, 4.5, 3, .9, mat="gravel", color="#a3988a", dz=.02, seed=42, lod=lod)
    patch(m, 9470, -4362, 4, 2.5, .2, mat="gravel", color="#a3988a", dz=.02, seed=43, lod=lod)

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
    # cars in the store's car park, work vans at the doors
    add("vehicles/compact", 9550, -4309, 40)
    add("vehicles/hatch", 9554, -4308, 40)
    add("vehicles/saloon", 9558, -4307, 40)
    add("vehicles/ducato", 9508, -4296, 40)
    add("vehicles/minivan", 9498, -4258, 40)
    add("vehicles/ducato", 9530, -4280, 45)
    add("vehicles/wagon", 9462, -4366, 30)
    add("vehicles/punto", 9463, -4205, 90)
    # furniture
    add("furniture/bollard", 9566, -4314, 0)
    add("furniture/bollard", 9549, -4317.5, 0)
    add("furniture/bollard", 9555, -4317, 0)
    add("furniture/bollard", 9561, -4316.5, 0)
    add("furniture/container", 9510, -4305, 40)
    add("furniture/container_green", 9545, -4276, 20)
    add("furniture/cabinet", 9540, -4282, 0)
    add("furniture/bin_steel", 9564, -4318, 0)
    return out