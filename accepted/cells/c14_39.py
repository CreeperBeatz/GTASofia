"""c14_39 — streets and courtyards: Nadezhda 4 (x 1000-1200, y 6200-6400).

Nine panel blocks (бл.421-439, 1963-1988) around big green courtyards with 123
mapped trees, a row of low shops along the south edge (Христо Силянов) and the
residential lane Патриарх Дамян on the east. The courtyards are pure lawn: no
desire lines, no benches, no bins - people walk over the grass instead.

This file adds:
  - worn soil desire lines from every block entrance to the nearest pavement or
    service road, clipped where a lane or a building stands in the way;
  - two longer worn connectors along the two big lawn courts;
  - small paved plazas at the two main entrances (бл.424, бл.423);
  - one courtyard transformer hut (ТП) north of бл.439.
Benches, bins and bike racks come through place() from the furniture module.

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

# ---- worn desire lines: block entrance -> pavement / service road
PATHS = [
    ((1014, 6247), (1014, 6239)),               # бл.425 (1984) south corner
    ((1057.5, 6274.5), (1052, 6274.5)),         # бл.424 (1964) west door -> green
    ((1141, 6290), (1138, 6290)),               # бл.426 (1984, 9 fl) west door
    ((1169, 6305), (1164, 6302)),               # бл.421 (1984, 9 fl) west door
    ((1039, 6349), (1043, 6340)),               # бл.438 (1963) north door
    ((1112, 6385), (1119, 6389)),               # бл.439 (1968) east door
    # longer worn connectors through the lawns
    ((1108, 6345.5), (1116, 6344), (1124, 6338), (1130, 6325), (1133, 6310), (1134.5, 6297)),  # blk 423 south face -> NE, along the court
    ((1040, 6320), (1038, 6332), (1038, 6344)), # west green, pavement -> blk 438 door
]

PLAZAS = [(1055.0, 6274.5, 5.0, 3.4, 0.0),      # blk 424 west entrance
          (1108.0, 6346.0, 5.0, 3.4, 0.0)]      # blk 423 south entrance
TP = (1092.0, 6357.0, 15.0)                     # transformer hut north of blk 439
# benches by the tree rows of the courts (x, y, rot)
BENCHES = [(1121.5, 6308.5, 270.0), (1133.0, 6329.0, 250.0), (1075.0, 6382.5, 180.0),
           (1101.0, 6387.5, 160.0), (1111.0, 6254.5, 90.0), (1056.0, 6348.0, 200.0)]
BINS = [(1053.0, 6276.0), (1108.0, 6347.0), (1041.5, 6341.5), (1136.0, 6294.5),
        (1138.5, 6291.0), (1113.5, 6383.5)]
RACKS = [(1160.0, 6213.5, 0.0), (1141.5, 6288.0, 90.0), (1122.0, 6210.0, 0.0)]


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
    parts = [g for g in (sf.get("building"), sf.get("water")) if g is not None and not g.is_empty]
    no = shapely.union_all(parts) if parts else None
    if no is not None:
        shapely.prepare(no)
    for pts in PATHS:
        P = _resample(pts, 1.0)
        _ribbon(m, P, 1.5 + 0.5 * r.random(), 0.08, r, _blocked(P, no, box))
    for cx, cy, w, h, rot in PLAZAS:
        a = math.radians(rot)
        ring = [(cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a))
                for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        m.polygon("paving", ring, z=lambda xs, ys: ground(xs, ys) + 0.10)
    if lod == 0:
        _tp_hut(m, *TP)


def place(cell):
    """Furniture: benches by the tree rows, bins by the doors, bike racks at the shops."""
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