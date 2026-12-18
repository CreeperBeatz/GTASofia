"""Mladost 1 west, cell c44_-2 (7000..7200, -2000..-1800) - streets and courtyards.

What is here: the fenced plot of DG 71 "Schastie" along Usmivka street, the
street fence of the school on its south-west facade, two pocket playgrounds at
the mapped leisure=playground points, concrete entrance pads and walks for the
first-phase panels (bl. 20/21/22/23), the supermarket porch, benches, bins,
bike racks and a clothesline in the green strip north of bl. 23.
Standalone: no imports from other gen/cells files.
"""
import math

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point
from ks import D, ground, rng

# ------------------------------------------------------------------ sizes
FENCE_H = 2.0            # yard fence, m
BASE_H = 0.35            # concrete base under the bars, m
BAR_PITCH = 0.34         # bar spacing, short runs
BAR_PITCH_LONG = 0.5     # ... long runs
POST_STEP = 5.0          # fence post spacing, m
PAD_DZ = 0.14            # concrete pad above terrain
PATH_DZ = 0.09           # worn dirt path above terrain
SAND_DZ = 0.10           # playground sand above terrain
WALK_DZ = 0.14           # paved walk above terrain

CONCRETE = "#b2aea5"
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"

# ------------------------------------------------------------------ helpers (copied, standalone)
def _gz(P):
    P = np.asarray(P, float)
    return np.asarray(ground(P[:, 0], P[:, 1]), float)


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        _ds(m, mat, (P[i, 0], P[i, 1], z[i] + v0), (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0),
            (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1), (P[i, 0], P[i, 1], z[i] + v1), color)


def _resample(pts, step):
    """Polyline with every edge cut into <= step-metre pieces (original vertices kept)."""
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.asarray(P)


def _at(P, k):
    """Point (x, y, z) at arc length k along the polyline P (z = 0 when 2D)."""
    tot = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    i = min(max(int(np.searchsorted(tot, k, "right")) - 1, 0), len(P) - 2)
    u = (k - tot[i]) / max(1e-9, tot[i + 1] - tot[i])
    x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * u
    y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * u
    z = P[i, 2] + (P[i + 1, 2] - P[i, 2]) * u if P.shape[1] > 2 else 0.0
    return x, y, z


def _split_run(P, t0, t1):
    """Polyline split at arc-length fractions t0..t1 (the gate gap)."""
    P = np.asarray(P, float)
    tot = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    i0 = min(max(int(np.searchsorted(tot, t0 * tot[-1], "right")) - 1, 0), len(P) - 2)
    i1 = min(max(int(np.searchsorted(tot, t1 * tot[-1], "right")) - 1, 0), len(P) - 2)
    a = np.array(_at(P, t0 * tot[-1])[:2])
    b = np.array(_at(P, t1 * tot[-1])[:2])
    return [np.vstack([P[:i0 + 1], a]), np.vstack([b, P[i1 + 1:]])]


def _bar_fence(m, P, h=FENCE_H, gate=None, seed="fence"):
    """Vertical metal bars on a concrete base - the standard Sofia yard fence."""
    P = np.asarray(P, float)
    r = rng(seed)
    col = METAL if r.random() < 0.5 else METAL_D
    runs = _split_run(P, *gate) if gate else [P]
    for R in runs:
        R = _resample(R, 2.5)
        R = np.column_stack([R, _gz(R)])
        L = LineString(R).length
        if L < 1.2:
            continue
        pitch = BAR_PITCH if L < 40 else BAR_PITCH_LONG
        _faces(m, "concrete", R, R[:, 2], -0.2, BASE_H, CONCRETE)
        n = max(2, int(round(L / POST_STEP)) + 1)
        for k in np.linspace(0, L, n):
            x, y, z = _at(R, k)
            m.box("metal", (x, y, z + BASE_H + (h - BASE_H) / 2), (0.08, 0.08, h - BASE_H),
                  color=col, bottom=False)
        nb = max(1, int(round(L / pitch)))
        for k in range(nb + 1):
            x, y, z = _at(R, L * k / nb)
            x2, y2, _ = _at(R, min(L, L * k / nb + 0.02))
            dx, dy = x2 - x, y2 - y
            l2 = math.hypot(dx, dy) or 1
            nx, ny = -dy / l2 * 0.025, dx / l2 * 0.025
            cb = RUST if r.random() < 0.13 else col
            _ds(m, "metal", (x - nx, y - ny, z + BASE_H), (x + nx, y + ny, z + BASE_H),
                (x + nx, y + ny, z + h - 0.04), (x - nx, y - ny, z + h - 0.04), cb)
        _faces(m, "metal", R, R[:, 2], h - 0.05, h, col)


def _pad(m, cx, cy, w, h, rot=0.0, dz=PAD_DZ, mat="concrete"):
    """Flat concrete (or sand) pad draped on the terrain."""
    g = affinity.rotate(shapely.geometry.box(-w / 2, -h / 2, w / 2, h / 2), rot)
    m.drape(mat, affinity.translate(g, cx, cy), dz=dz, step=2)


def _path(m, pts, w=1.6, mat="soil", dz=PATH_DZ):
    """Worn dirt path (or paved walk) following the terrain."""
    m.ribbon(mat, pts, w, z=lambda xs, ys: ground(xs, ys) + dz)


def _clothesline(m, a, b, sag=0.16):
    """Two poles with three sagging wires."""
    za, zb = ground(*a), ground(*b)
    top_a = (a[0], a[1], za + 1.9)
    top_b = (b[0], b[1], zb + 1.9)
    m.tube("metal_dark", [(a[0], a[1], za), top_a], 0.045, 6)
    m.tube("metal_dark", [(b[0], b[1], zb), top_b], 0.045, 6)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + 1.9 - sag)
    for v in (1.8, 1.5, 1.2):
        m.tube("metal", [top_a, (mid[0], mid[1], mid[2] + (v - 1.8)), top_b], 0.012, 4)


def _in_box(x, y, cell, pad=1.0):
    b = D.cells[cell]["bounds"]
    return b[0] - pad <= x <= b[2] + pad and b[1] - pad <= y <= b[3] + pad


def _edge_frame(ring, i):
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1e-9
    return p, q, dx / L, dy / L, L


def _stair_pads(m, cell, bid, off=1.7, w=3.4, h=2.4):
    """Concrete pad in front of every mapped staircase entrance that is inside the cell."""
    b = D.by_id[bid]
    ring = b["ring"]
    for e in b.get("entrances", []):
        p, q, dx, dy, L = _edge_frame(ring, e["edge"])
        t = min(e.get("at", 0), L)            # metres along the edge (dx, dy are unit)
        x, y = p[0] + dx * t, p[1] + dy * t
        cx, cy = x + dy * off, y - dx * off
        if not _in_box(cx, cy, cell):
            continue
        _pad(m, cx, cy, w, h, rot=math.degrees(math.atan2(dy, dx)))


def _road_edge_pad(m, cell, bid, off=2.2, w=4.5, h=3.0):
    """Pad on the building edge that faces the nearest road (no entrance mapped)."""
    b = D.by_id[bid]
    ring = b["ring"]
    cands = [e for e in b["edges"] if e["party"] < 0.5] or b["edges"]
    e = min(cands, key=lambda e: e.get("road_dist", 99))
    p, q, dx, dy, L = _edge_frame(ring, e["i"])
    cx, cy = (p[0] + q[0]) / 2 + dy * off, (p[1] + q[1]) / 2 - dx * off
    if not _in_box(cx, cy, cell):
        return
    _pad(m, cx, cy, w, h, rot=math.degrees(math.atan2(dy, dx)))


# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    if lod >= 1:
        # far view: only the main walks read from above
        _path(m, [(7132, -1864), (7137, -1856)], 2.2, "paving", WALK_DZ)
        _path(m, [(7088, -1922), (7098, -1917)], 1.4)
        return

    # ---- kindergarten "Schastie" plot fence (rotated rectangle of the mapped area)
    _bar_fence(m, [(7114.4, -1848.6), (7198, -1928.3)], gate=(0.172, 0.204), seed="kg-fence-sw")
    _bar_fence(m, [(7160.9, -1800.2), (7114.4, -1848.6)], seed="kg-fence-nw")
    # gate walk to the kindergarten entrance porch
    _path(m, [(7132, -1864), (7137, -1856)], 2.2, "paving", WALK_DZ)
    _pad(m, 7136, -1860, 4.5, 3.0, rot=-43)

    # ---- school street fence along the south-west facade
    _bar_fence(m, [(7199.1, -1966.7), (7170.0, -1997.2)], seed="school-fence")

    # ---- pocket playgrounds at the mapped points
    _pad(m, 7083, -1923, 12, 9, rot=0, dz=SAND_DZ, mat="sand")
    _pad(m, 7070, -1964, 12, 9, rot=0, dz=SAND_DZ, mat="sand")
    _path(m, [(7088, -1922), (7098, -1917)], 1.4)          # to the service road
    _path(m, [(7075, -1963), (7088, -1966)], 1.4)          # to the crossing place

    # ---- entrance pads
    _stair_pads(m, cell, "w166111161")                     # bl. 22, five staircases
    _stair_pads(m, cell, "w166111214")                     # bl. 23 (only the ones inside)
    _road_edge_pad(m, cell, "w166111003")                  # bl. 20
    _road_edge_pad(m, cell, "w166111081")                  # bl. 21
    _road_edge_pad(m, cell, "w166110239")                  # office
    _road_edge_pad(m, cell, "w1241955493")                 # Cibalab lab
    # supermarket forecourt on the south-east side (the service-road side; the
    # north-east zig-zag is facade relief, the wall line is behind it)
    _pad(m, 7067.9, -1901.4, 10, 4, rot=45)
    _path(m, [(7072, -1900), (7079, -1894)], 1.5)

    # ---- clothesline in the green strip north of bl. 23
    _clothesline(m, (7092, -1845), (7101, -1839))


def place(cell):
    z = lambda x, y, dz=0.06: ground(x, y) + dz
    # ---- playground 1 (7083, -1923)
    yield "furniture/swing", 7080, -1924, z(7080, -1924, 0.10), 135, 1.0
    yield "furniture/slide", 7086, -1921, z(7086, -1921, 0.10), -45, 1.0
    yield "furniture/climbing_frame", 7082, -1927, z(7082, -1927, 0.10), 0, 1.0
    yield "furniture/bench", 7078, -1929.5, z(7078, -1929.5), 45, 1.0
    yield "furniture/bench_iron", 7088, -1917.5, z(7088, -1917.5), 225, 1.0
    yield "furniture/bin_steel", 7089.5, -1924.5, z(7089.5, -1924.5), 0, 1.0
    # ---- playground 2 (7070, -1964)
    yield "furniture/seesaw", 7070, -1964, z(7070, -1964, 0.10), 30, 1.0
    yield "furniture/spring_rider", 7073, -1966, z(7073, -1966, 0.10), -60, 1.0
    yield "furniture/swing", 7067, -1966, z(7067, -1966, 0.10), 135, 1.0
    yield "furniture/bench", 7065, -1958.5, z(7065, -1958.5), 45, 1.0
    yield "furniture/bin_steel", 7075.5, -1962, z(7075.5, -1962), 0, 1.0
    # ---- bus stops "Umbana"
    yield "furniture/bin_steel", 7021, -1919.5, z(7021, -1919.5, 0.13), 0, 1.0
    yield "furniture/bin_steel", 7013.5, -1948.5, z(7013.5, -1948.5, 0.13), 0, 1.0
    yield "furniture/bench_iron", 7024, -1926, z(7024, -1926, 0.13), 135, 1.0
    # ---- kindergarten: bike racks by the gate, bench and bin inside the plot
    yield "furniture/bike_rack", 7135.5, -1861, z(7135.5, -1861), 45, 1.0
    yield "furniture/bike_rack", 7137, -1862.5, z(7137, -1862.5), 45, 1.0
    yield "furniture/bench", 7145, -1874, z(7145, -1874), 225, 1.0
    yield "furniture/bin_steel", 7140, -1875, z(7140, -1875), 0, 1.0
    # ---- school: bike racks and a bench on the pavement by the fence
    yield "furniture/bike_rack", 7172, -1988, z(7172, -1988, 0.13), 45, 1.0
    yield "furniture/bench", 7174.5, -1985.5, z(7174.5, -1985.5, 0.13), 45, 1.0
    # ---- supermarket forecourt
    yield "furniture/bin_steel", 7066.5, -1899.5, z(7066.5, -1899.5, 0.14), 0, 1.0
    # bollards on the building side of the service road, flanking the forecourt
    yield "furniture/bollard", 7065.8, -1902.3, z(7065.8, -1902.3, 0.14), 0, 1.0
    yield "furniture/bollard", 7067.2, -1900.8, z(7067.2, -1900.8, 0.14), 0, 1.0
    yield "furniture/bollard", 7068.7, -1899.2, z(7068.7, -1899.2, 0.14), 0, 1.0