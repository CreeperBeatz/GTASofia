"""c14_38 — streets and courtyards: Nadezhda 2 West (x 1000-1200, y 6000-6200).

The cell is a mix: two big panel slabs (бл.244, бл.241) on the east, the L-shaped
бл.263 with ground-floor shops on the west, a 1960s clinic, a 1962 seven-storey
slab and a village strip of small houses along the north edge (Христо Силянов).
Everything is separated by yards and worn dirt; almost no desire lines are mapped.

This file adds, from the ground up:
  - worn soil desire lines (ribbons 2 cm above the grass) from every block
    entrance to the nearest pavement, clipped where a traffic lane or a
    building stands in the way;
  - a small paved plaza at the бл.263 shop corner;
  - one courtyard transformer hut (ТП) on the central green;
  - nothing else: the village gardens keep their fences and gates.

Deterministic: every random draw comes from rng(cell, ...). No imports from
other gen/cells or gen/landmarks files.
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

try:
    if D.region != "r1_3":
        D.use("r1_3")
except RuntimeError:
    pass                                        # the pipeline already loaded this region

CELL = "c14_38"

# ---- worn desire lines: building entrance -> pavement (surveyed on the ground,
#      lane-free; start points 1-2 m clear of the walls). Each is a polyline.
PATHS = [
    ((1041, 6091), (1046, 6095)),               # бл.263 shop corner -> pavement
    ((1143, 6076.3), (1140, 6080.3)),           # бл.241 SW corner door
    ((1035, 6118), (1032, 6114)),               # w538579753 (2011, 7 fl)
    ((1011, 6139), (1007, 6135)),               # w538579751 (7 fl)
    ((1063, 6161), (1069, 6167)),               # w538579758 (1962 slab)
    ((1180, 6030), (1180, 6039)),               # бл.244 NW face -> Лиса гора yard
    ((1099, 6196.2), (1099, 6199.2)),           # village restaurant door -> footway
    ((1121, 6194.6), (1121, 6199.4)),           # village house door -> footway
    ((1160, 6195.6), (1160, 6199.6)),           # village house door -> footway
]

PLAZA = (1045.0, 6090.0, 7.0, 4.0, 40.0)        # cx, cy, w, h, rot at the бл.263 shops
TP = (1120.0, 6096.0, 25.0)                     # transformer hut on the central green
# benches on the central green (x, y, rot)
BENCHES = [(1095.0, 6110.0, 250.0), (1080.0, 6108.0, 20.0), (1088.0, 6100.0, 300.0)]
BINS = [(1046.0, 6090.0), (1142.0, 6078.0), (1070.0, 6166.0), (1096.5, 6197.5)]
RACKS = [(1052.0, 6082.0, 90.0), (1101.0, 6198.6, 0.0)]   # bike racks: shop corner, village


def _resample(P, step):
    P = np.asarray(P, float)
    d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if d[-1] < 1e-6:
        return P
    s = np.r_[0.0, np.arange(step, d[-1], step), d[-1]]
    return np.column_stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])])


def _blocked(P, no, box):
    """True where a resampled point must not carry a path: lane, building, outside the cell."""
    x0, y0, x1, y1 = box
    out = (P[:, 0] < x0 + 0.3) | (P[:, 0] > x1 - 0.3) | (P[:, 1] < y0 + 0.3) | (P[:, 1] > y1 - 0.3)
    if no is not None:
        out |= np.asarray(shapely.intersects(no, shapely.points(P)))
    for i, (x, y) in enumerate(P):
        if not out[i] and R.in_lane(x, y):
            out[i] = True
    return out


def _ribbon(m, P, w, dz, rr, blocked):
    """A worn strip along polyline P: quads on the terrain, ragged edges, lane holes."""
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    hw = w / 2.0 * (0.8 + 0.4 * np.array([rr.random() for _ in P]))
    z = ground(P[:, 0], P[:, 1]) + dz
    L, Rt = P + N * hw[:, None], P - N * hw[:, None]
    for k in range(len(P) - 1):
        if blocked[k] or blocked[k + 1]:
            continue
        a = (L[k, 0], L[k, 1], z[k]); b = (Rt[k, 0], Rt[k, 1], z[k])
        c = (Rt[k + 1, 0], Rt[k + 1, 1], z[k + 1]); d = (L[k + 1, 0], L[k + 1, 1], z[k + 1])
        m.quad("soil", a, b, c, d, color=(0.93 + 0.1 * rr.random(),) * 3 if rr.random() < 0.25 else None)


def _tp_hut(m, x, y, rot):
    """Courtyard transformer hut: 2.2 x 1.6 x 2.3 m concrete box, steel door, vent."""
    a = math.radians(rot)
    z = ground(x, y)
    c, s = math.cos(a), math.sin(a)
    def pt(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    ring = [pt(-1.1, -0.8), pt(1.1, -0.8), pt(1.1, 0.8), pt(-1.1, 0.8)]
    m.prism("concrete", ring, z - 0.05, z + 2.3, color="#b9b4a6")
    m.prism("concrete", [pt(-1.18, -0.88), pt(1.18, -0.88), pt(1.18, 0.88), pt(-1.18, 0.88)], z + 2.3, z + 2.42, color="#a8a396")
    u0, v0, u1 = -0.42, 0.81, 0.42               # door on the +v face, 3 cm clear of the wall
    m.quad("metal_dark", (x + u0 * c - v0 * s, y + u0 * s + v0 * c, z + 0.05),
           (x + u1 * c - v0 * s, y + u1 * s + v0 * c, z + 0.05),
           (x + u1 * c - v0 * s, y + u1 * s + v0 * c, z + 1.85),
           (x + u0 * c - v0 * s, y + u0 * s + v0 * c, z + 1.85))
    m.tube("metal_dark", [pt(0.9, 0.82) + (z + 2.0,), pt(0.9, 1.02) + (z + 2.0,)], 0.07, sides=6)


def build(cell, m, lod):
    r = rng(cell, "paths")
    sf = surfaces(cell)
    box = D.cells[cell]["bounds"]
    bld = sf.get("building")
    parts = [g for g in (bld, sf.get("water")) if g is not None and not g.is_empty]
    no = shapely.union_all(parts) if parts else None
    if no is not None:
        shapely.prepare(no)
    for pts in PATHS:
        P = _resample(pts, 1.0)
        _ribbon(m, P, 1.5 + 0.5 * r.random(), 0.08, r, _blocked(P, no, box))
    # paved plaza at the shop corner (2 cm above the grass, below the pavement level)
    cx, cy, w, h, rot = PLAZA
    a = math.radians(rot)
    ring = [(cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a))
            for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    m.polygon("paving", ring, z=lambda xs, ys: ground(xs, ys) + 0.10)
    if lod == 0:
        _tp_hut(m, *TP)


def place(cell):
    """Furniture: benches on the green, bins by the doors, bike racks."""
    r = rng(cell, "furniture")
    sf = surfaces(cell)
    pav = shapely.union_all([g for g in (sf.get("pavement"), sf.get("path_paved")) if g is not None and not g.is_empty])
    shapely.prepare(pav)
    def z(x, y):
        return ground(x, y) + (0.13 if pav.contains(shapely.Point(x, y)) else 0.0)
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    for x, y, rot in RACKS:
        yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0