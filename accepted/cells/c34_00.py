"""c34_00: kindergarten ДГ №34 „Брезичка" yard + panel-block courtyards.

What is here: the standard Sofia yard fence (metal bars on a concrete base) around
the part of the kindergarten yard that lies in this cell, a worn soil path from the
gate to the kindergarten door, the play corner (swings, slide, climbing frame,
seesaw, spring rider) and a few benches / bins under the trees.
Sizes: fence h 1.9 m, bars ~2 cm on a 0.62 m pitch, posts every 5 m;
paths 1.2-1.6 m wide, soil, 9 cm above the yard surface.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import ground, rng
from ks.data import surfaces

# ---- the kindergarten yard (w313757406), clipped to this cell (y >= -1601) ----
RING = [(5053, -1549), (5112, -1641), (5158, -1614), (5152, -1553),
        (5161, -1549), (5161, -1521), (5150, -1502), (5099, -1528), (5086, -1532)]
# clipped runs: the two segments that leave the cell are cut at y = -1601
# clipped runs: the two segments that leave the cell are cut at y = -1601;
# the list holds fence SEGMENTS so the two gates stay open
RUNS = [
    [(5086.4, -1601), (5070.6, -1576.4)],                                   # west run, gate gap
    [(5068.7, -1573.4), (5053, -1549), (5086, -1532), (5099, -1528), (5150, -1502)],
    [(5159, -1521), (5159, -1533.5)],                                       # east run, gate gap
    [(5159, -1537.5), (5159, -1549), (5152, -1553), (5156.7, -1601)],
]
GATE_A = (5069.6, -1574.9)          # the yard gate, in the gap above
FENCE_H = 1.9
PATHS = [                           # worn soil paths (x, y) polylines, width
    ([GATE_A, (5076, -1576), (5080, -1583)], 1.6),                 # gate -> kindergarten porch
    ([(5080, -1583), (5086, -1568), (5100, -1560), (5120, -1552), (5140, -1548), (5150, -1540)], 1.4),
    ([(5148, -1575), (5146, -1560), (5140, -1548)], 1.0),          # through the play corner
    ([(5159, -1535.5), (5150, -1540)], 1.2),                       # east gate -> yard loop
]
PLAY = [(5148, -1575, 0, "swing"), (5150, -1560, 90, "slide"), (5125, -1547, 0, "climbing_frame"),
        (5070, -1578, 30, "seesaw"), (5140, -1546, 180, "spring_rider")]
BENCHES = [(5146, -1538, 180, "bench"), (5096, -1546, 90, "bench_iron"), (5045, -1529, 270, "bench"),
           (5076, -1587, 45, "bench")]
BINS = [(5128, -1549), (5102, -1562)]

METAL = "#5d6165"
METAL_D = "#4a4e52"
CONCRETE = "#a9a49a"


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides (two windings)."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i][0], P[i][1], z[i] + v0); b = (P[i + 1][0], P[i + 1][1], z[i + 1] + v0)
        c = (P[i + 1][0], P[i + 1][1], z[i + 1] + v1); d = (P[i][0], P[i][1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _post(m, mat, x, y, zb, h, s=0.07, color=None):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


def _bar_fence(m, P, z, h, r):
    """Vertical metal bars on a concrete base: the standard Sofia yard fence."""
    P = np.asarray(P, float)
    zz = np.asarray([ground(x, y) for x, y in P])
    L = LineString(P.tolist()).length
    pitch = 0.62 if L < 150 else 0.9
    pstep = 5.0 if L < 120 else 7.0
    col = METAL if r.random() < 0.5 else METAL_D
    hb = min(0.45, max(0.25, h * 0.22))
    _faces(m, "concrete", P, zz, -0.2, hb, CONCRETE)
    _faces(m, "concrete", P, zz, hb, hb + 0.04)
    top = h - 0.04
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(round(s[-1] / pstep)) + 1)
    for k in np.linspace(0, s[-1], n):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        _post(m, "metal", x, y, zz[i] + (zz[i + 1] - zz[i]) * t + hb, top - hb, 0.08, col)
    nb = max(1, int(s[-1] / pitch))
    for k in range(nb + 1):
        u = s[-1] * k / nb
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        z0 = zz[i] + (zz[i + 1] - zz[i]) * t + hb
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.012, dx / L2 * 0.012
        cb = "#8a5a3a" if r.random() < 0.15 else col
        _ds(m, "metal", (x - nx, y - ny, z0), (x + nx, y + ny, z0),
            (x + nx, y + ny, z0 + top - hb), (x - nx, y - ny, z0 + top - hb), cb)
    _faces(m, "metal", P, zz, top, top + 0.05, col)


def worn(m, pts, w, mat="soil", dz=0.09):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, 2)


def build(cell, m, lod):
    if lod != 0:
        return                                     # far away the fence is not worth any triangle
    r = rng(cell, "yard_fence")
    for P in RUNS:
        _bar_fence(m, P, [ground(x, y) for x, y in P], FENCE_H, r)
    for pts, w in PATHS:
        worn(m, pts, w)


def place(cell):
    sf = surfaces(cell)
    z = lambda x, y: ground(x, y) + (0.13 if any(g.contains(Point(x, y)) for g in (sf.get("pavement"), sf.get("path_paved"))) else 0.06)
    for x, y, rot, kind in PLAY:
        yield "furniture/" + kind, x, y, z(x, y), rot, 1.0
    for x, y, rot, kind in BENCHES:
        yield "furniture/" + kind, x, y, z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0