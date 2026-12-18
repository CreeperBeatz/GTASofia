"""c54_-6: the middle of Druzhba 2 - the yard of DG 185 "Zvezdichka" (north half, the
fence continues into c54_-7), the restaurant terrace on the pavement in front of the
shop row and the doner kiosk by Hans Andersen street. Helpers copied on purpose."""
import math
import numpy as np
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

METAL = "#7d8388"; METAL_D = "#666c72"; RUST = "#7d6b55"; CONCRETE = "#b2aea5"
GATE_C = "#5b6e63"          # painted green gate leaves

# ------------------------------------------------------------------ helpers
def _resample(pts, step=2.5):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b); n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n; P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.asarray(P)

def _ds(m, mat, a, b, c, d, color=None):
    m.quad(mat, a, b, c, d, color); m.quad(mat, d, c, b, a, color)

def _faces(m, mat, P, z, v0, v1, color=None):
    for i in range(len(P) - 1):
        _ds(m, mat, (P[i, 0], P[i, 1], z[i] + v0), (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0),
            (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1), (P[i, 0], P[i, 1], z[i] + v1), color)

def _run(m, P, h, r, color):
    """One fence run: concrete base, posts, vertical bars, top rail. P resampled, z from ground."""
    z = np.asarray(ground(P[:, 0], P[:, 1]), float)
    L = float(LineString(P).length)
    if L < 0.4: return
    pitch = 0.34 if L < 25 else 0.5 if L < 80 else 0.62 if L < 150 else 0.9
    pstep = 2.5 if L < 40 else 5.0 if L < 120 else 7.0
    hb = min(0.45, max(0.25, h * 0.22)); top = h - 0.04
    _faces(m, "concrete", P, z, -0.15, hb, CONCRETE)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    def at(u):
        i = min(max(int(np.searchsorted(s, u, "right")) - 1, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        return (P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t, P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t,
                z[i] + (z[i + 1] - z[i]) * t, P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1])
    for k in np.linspace(0, s[-1], max(2, int(round(s[-1] / pstep)) + 1)):
        x, y, zz, _, _ = at(k)
        m.box("metal", (x, y, zz + hb + (top - hb) / 2), (0.09, 0.09, top - hb), color=color, bottom=False)
    nb = max(1, int(s[-1] / pitch))
    for k in range(nb + 1):
        x, y, zz, dx, dy = at(s[-1] * k / nb)
        L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.025, dx / L2 * 0.025
        cb = RUST if r.random() < 0.15 else color
        _ds(m, "metal", (x - nx, y - ny, zz + hb), (x + nx, y + ny, zz + hb),
            (x + nx, y + ny, zz + top), (x - nx, y - ny, zz + top), cb)
    _faces(m, "metal", P, z, top, top + 0.05, color)

def fence(m, sides, h=1.8, r=None, color=METAL):
    """sides: list of polylines; parts that would block a car are cut out (R.clear)."""
    for side in sides:
        for seg in R.clear(LineString(side).coords, 0.5):
            P = _resample(seg)
            if len(P) > 1: _run(m, P, h, r, color)

def gate_leaf(m, p, q, z0, r, h=1.7):
    """One gate leaf: frame + dense bars, from p to q (2D)."""
    P = _resample([p, q], 0.5); z = float(ground(*p))
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * 0.03, dx / L * 0.03
    for v0, v1 in ((0.08, 0.16), (h - 0.12, h - 0.04)):
        _ds(m, "metal", (p[0] - nx, p[1] - ny, z0 + v0), (q[0] - nx, q[1] - ny, z0 + v0),
            (q[0] - nx, q[1] - ny, z0 + v1), (p[0] - nx, p[1] - ny, z0 + v1), GATE_C)
    for u in np.arange(0.06, L, 0.16):
        x, y = p[0] + dx * u / L, p[1] + dy * u / L
        _ds(m, "metal", (x - nx, y - ny, z0 + 0.1), (x + nx, y + ny, z0 + 0.1),
            (x + nx, y + ny, z0 + h - 0.06), (x - nx, y - ny, z0 + h - 0.06), GATE_C)
    for (x, y) in (p, q):
        m.box("metal", (x, y, z0 + h / 2), (0.1, 0.1, h), color=GATE_C, bottom=False)

def path(m, pts, w, mat="gravel", dz=0.08, color=None):
    """A worn / paved path strip draped over the terrain."""
    P = _resample(pts, 3.0)
    for a, b in zip(P[:-1], P[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        za, zb = float(ground(*a)) + dz, float(ground(*b)) + dz
        _ds(m, mat, (a[0] - nx, a[1] - ny, za), (b[0] - nx, b[1] - ny, zb),
            (b[0] + nx, b[1] + ny, zb), (a[0] + nx, a[1] + ny, za), color)

def sandbox(m, x, y, s=2.4):
    z = float(ground(x, y))
    for dx, dy, sx, sy in ((0, -s / 2, s + 0.24, 0.12), (0, s / 2, s + 0.24, 0.12), (-s / 2, 0, 0.12, s), (s / 2, 0, 0.12, s)):
        m.box("wood", (x + dx, y + dy, z + 0.14), (sx, sy, 0.28), color="#98826a", bottom=False)
    m.polygon("sand", [(x - s / 2, y - s / 2), (x + s / 2, y - s / 2), (x + s / 2, y + s / 2), (x - s / 2, y + s / 2)], z=z + 0.10)

def bed(m, x0, y0, x1, y1, r):
    """A small flower bed: soil + a few shrubs."""
    z = float(ground((x0 + x1) / 2, (y0 + y1) / 2))
    m.polygon("soil", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z=z + 0.10, color="#6d5844")
    for _ in range(4):
        x = x0 + 0.4 + r.random() * (x1 - x0 - 0.8); y = y0 + 0.4 + r.random() * (y1 - y0 - 0.8)
        m.box("leaf", (x, y, z + 0.35), (0.5, 0.5, 0.5), color="#5e7a42")

def _patch(m, x, y, rad, mat="sand", color="#c4b48c"):
    """A flat sand / gravel patch under playground equipment."""
    z = float(ground(x, y)) + 0.05
    ring = [(x + rad * math.cos(a), y + rad * math.sin(a)) for a in [2 * math.pi * k / 8 for k in range(8)]]
    m.polygon(mat, ring, z=z, color=color)

def _chair(m, x, y, z, rot):
    """One cafe chair facing rot degrees (0 = +x)."""
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    def px(ox, oy): return (x + ox * ca - oy * sa, y + ox * sa + oy * ca)
    m.box("wood", (x, y, z + 0.44), (0.40, 0.40, 0.045), rot=rot, color="#a8906e", bottom=False)
    for ox, oy in ((0.16, 0.16), (-0.16, 0.16), (0.16, -0.16), (-0.16, -0.16)):
        cx, cy = px(ox, oy); m.box("metal", (cx, cy, z + 0.21), (0.035, 0.035, 0.42), color=METAL_D, bottom=False)
    bx, by = px(-0.19, 0.0)
    m.box("wood", (bx, by, z + 0.66), (0.04, 0.40, 0.42), rot=rot, color="#a8906e", bottom=False)

def _cafe_table(m, x, y, z):
    m.revolve("plastic", [(0.0, 0.70), (0.36, 0.70), (0.36, 0.74), (0.0, 0.74)], (x, y, z), 10, "#cfc9ba")
    m.tube("metal", [(x, y, z + 0.02), (x, y, z + 0.70)], 0.035, 6, METAL_D)
    m.polygon("metal", [(x + 0.20 * math.cos(a), y + 0.20 * math.sin(a)) for a in [2 * math.pi * k / 8 for k in range(8)]], z=z + 0.02, color=METAL_D)

def _parasol(m, x, y, z, color):
    m.tube("metal_dark", [(x, y, z), (x, y, z + 2.30)], 0.03, 6, METAL_D)
    m.revolve("fabric", [(0.0, 2.30), (0.55, 2.20), (1.25, 1.96)], (x, y, z), 10, color)
    m.tube("metal", [(x, y, z + 2.30), (x, y, z + 2.42)], 0.02, 5, METAL_D)

# ------------------------------------------------------------------ the yard of DG 185, north half
def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "dg185")
    fence(m, [
        [(9091.0, -2747.8), (9124.0, -2747.8)],               # N, west of the gate
        [(9128.0, -2747.8), (9175.0, -2747.8)],               # N, east of the gate
        [(9091.0, -2747.8), (9091.0, -2800.0)],               # W, down to the cell edge
        [(9175.0, -2747.8), (9175.0, -2800.0)],               # E, down to the cell edge
    ], h=1.8, r=r)
    z = float(ground(9126.0, -2747.8))
    gate_leaf(m, (9124.1, -2747.8), (9126.0, -2747.2), z, r)   # half-open leaves
    gate_leaf(m, (9126.0, -2747.2), (9127.9, -2747.8), z, r)
    path(m, [(9126.0, -2747.4), (9126.0, -2754.2)], 3.0, "paving", 0.10)          # gate -> north facade
    path(m, [(9128.0, -2750.6), (9140.0, -2750.9), (9152.0, -2751.4)], 2.0, "gravel", 0.08)
    path(m, [(9124.0, -2750.6), (9112.0, -2750.9), (9100.0, -2751.2)], 2.0, "gravel", 0.08)
    bed(m, 9121.6, -2750.4, 9124.2, -2748.6, r)
    bed(m, 9127.8, -2750.4, 9130.4, -2748.6, r)

    # ---- the restaurant terrace on the pavement in front of the shop row
    path(m, [(9131.5, -2635.4), (9141.0, -2635.4)], 6.6, "paving", 0.10)
    for i, tx in enumerate((9133.5, 9136.5, 9139.5)):
        zt = float(ground(tx, -2635.4)) + 0.10
        _cafe_table(m, tx, -2635.4, zt)
        for a in (90 + i * 17, 210 + i * 17, 330 + i * 17):
            ar = math.radians(a)
            _chair(m, tx + 0.80 * math.cos(ar), -2635.4 + 0.80 * math.sin(ar), zt, a + 180)
    _parasol(m, 9135.0, -2636.2, float(ground(9135.0, -2636.2)) + 0.10, "#8d5a44")
    _parasol(m, 9138.0, -2636.2, float(ground(9138.0, -2636.2)) + 0.10, "#66705f")

    # ---- sand under the two mapped OSM playgrounds (the shared props leave them bare)
    _patch(m, 9043.0, -2795.0, 3.0)
    _patch(m, 9131.0, -2718.0, 3.0)

    # ---- the doner kiosk: a little paved apron with one table (kept out of the lane)
    if not R.in_lane(9192.9, -2608.0, 0.8):
        path(m, [(9192.9, -2610.3), (9192.9, -2605.7)], 2.2, "paving", 0.10)
        _cafe_table(m, 9192.6, -2608.0, float(ground(9192.6, -2608.0)) + 0.10)
        _chair(m, 9193.4, -2608.6, float(ground(9193.4, -2608.6)) + 0.10, 250)
        _chair(m, 9193.4, -2607.4, float(ground(9193.4, -2607.4)) + 0.10, 200)

def place(cell):
    # benches and bins along the north walkway of DG 185
    yield "furniture/bench", 9136.0, -2750.6, float(ground(9136.0, -2750.6)) + 0.07, 270, 1.0
    yield "furniture/bench", 9146.5, -2751.0, float(ground(9146.5, -2751.0)) + 0.07, 270, 1.0
    yield "furniture/bin_steel", 9123.0, -2749.0, float(ground(9123.0, -2749.0)) + 0.07, 0, 1.0
    yield "furniture/bin_steel", 9152.5, -2751.6, float(ground(9152.5, -2751.6)) + 0.07, 0, 1.0
    yield "furniture/bin_steel", 9142.6, -2634.2, float(ground(9142.6, -2634.2)) + 0.11, 0, 1.0
    # the two mapped OSM playgrounds, west and north of the kindergarten
    yield "furniture/swing", 9041.5, -2793.0, float(ground(9041.5, -2793.0)) + 0.08, 20, 1.0
    yield "furniture/slide", 9045.5, -2797.0, float(ground(9045.5, -2797.0)) + 0.08, 210, 1.0
    yield "furniture/climbing_frame", 9042.0, -2798.5, float(ground(9042.0, -2798.5)) + 0.08, 100, 1.0
    yield "furniture/bench", 9046.0, -2792.0, float(ground(9046.0, -2792.0)) + 0.07, 250, 1.0
    yield "furniture/bin_steel", 9040.0, -2792.0, float(ground(9040.0, -2792.0)) + 0.07, 0, 1.0
    yield "furniture/swing", 9129.0, -2716.5, float(ground(9129.0, -2716.5)) + 0.08, 30, 1.0
    yield "furniture/slide", 9134.0, -2720.0, float(ground(9134.0, -2720.0)) + 0.08, 200, 1.0
    yield "furniture/climbing_frame", 9128.5, -2721.0, float(ground(9128.5, -2721.0)) + 0.08, 120, 1.0
    yield "furniture/bench", 9135.0, -2715.5, float(ground(9135.0, -2715.5)) + 0.07, 260, 1.0
    yield "furniture/bin_steel", 9135.0, -2722.5, float(ground(9135.0, -2722.5)) + 0.07, 0, 1.0
    # shrubs along the north and west fences, inside
    r = rng(cell, "shrubs6")
    for x in range(9096, 9172, 8):
        if r.random() < 0.6:
            yield "trees/shrub", x + r.random() * 2, -2749.4 - r.random(), float(ground(x, -2749.4)) + 0.06, r.random() * 360, 0.8 + r.random() * 0.5
    for y in range(-2756, -2796, 8):
        if r.random() < 0.6:
            yield "trees/shrub", 9092.6 + r.random(), y + r.random() * 2, float(ground(9092.6, y)) + 0.06, r.random() * 360, 0.8 + r.random() * 0.5