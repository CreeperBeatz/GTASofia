"""c54_-7: the Druzhba 2 northern edge - blk. 260, the yard of DG 144 "Hans Christian Andersen"
with its fence, gates, paths and playground, the small shops row and the football pitch.
Own geometry; helpers copied here on purpose (cell files stand alone)."""
import math
import numpy as np
from shapely.geometry import LineString, Point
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

def _run(m, P, h, r, color, bars=True):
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
    if bars:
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

# ------------------------------------------------------------------ the yard of DG 144
# fence ring, inset ~1.3 m from the mapped plot; gaps: N gate (9128..9132),
# the open corner where the footway enters (NW), service gate S (9166..9170)
NG, EG, SG = (9128.0, 9132.0), None, (9166.0, 9170.0)

def _fence_sides():
    return [
        [(9087.5, -2853.0), (NG[0], -2853.0)],                       # N, west of the gate (NW corner left open for the footway)
        [(NG[1], -2853.0), (9182.2, -2853.0)],                       # N, east of the gate
        [(9182.2, -2853.0), (9182.2, -2926.0)],                      # E, along Hans Andersen street
        [(9182.2, -2926.0), (9173.0, -2939.4)],                      # SE diagonal
        [(9173.0, -2939.4), (SG[1], -2939.4)],                       # S of the east part, east of the service gate
        [(SG[0], -2939.4), (9138.8, -2939.4)],                       # ... west of it
        [(9138.8, -2939.4), (9138.8, -2950.9)],                      # the step
        [(9138.8, -2950.9), (9081.3, -2950.9)],                      # S, the south strip
        [(9081.3, -2950.9), (9081.3, -2856.0)],                      # W
    ]

def _paths():
    return [
        ([(9130.0, -2852.0), (9130.0, -2861.5)], 3.0, "paving", 0.10),        # gate -> north facade
        ([(9132.0, -2855.5), (9152.0, -2856.5), (9165.0, -2862.0), (9172.0, -2875.0), (9176.0, -2895.0), (9176.0, -2915.0), (9170.0, -2930.0), (9168.0, -2938.5)], 2.0, "gravel", 0.08),   # gate -> east yard -> service gate, past the pitch
        ([(9152.0, -2922.0), (9135.0, -2930.0), (9118.0, -2938.0), (9106.0, -2943.0)], 2.0, "gravel", 0.08),   # branch to the south playground
    ]

def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "dg144")
    fence(m, _fence_sides(), h=1.8, r=r)
    z = float(ground(9130.0, -2853.0))
    gate_leaf(m, (NG[0] + 0.1, -2853.0), (9130.0, -2852.4), z, r)     # half-open leaves
    gate_leaf(m, (9130.0, -2852.4), (NG[1] - 0.1, -2853.0), z, r)
    gate_leaf(m, (SG[0] + 0.1, -2939.4), (SG[1] - 0.1, -2939.4), float(ground(9168.0, -2939.4)), r)
    for pts, w, mat, dz in _paths(): path(m, pts, w, mat, dz)
    sandbox(m, 9108.0, -2945.0)
    bed(m, 9125.2, -2856.6, 9128.0, -2854.0, r)
    bed(m, 9132.0, -2856.6, 9134.8, -2854.0, r)
    # sand under the DG 144 playground gear
    for px, py, rad in ((9104.0, -2932.0, 2.8), (9113.0, -2941.0, 2.6), (9121.0, -2931.0, 2.8)):
        _patch(m, px, py, rad)

    # ---- the southern half of the DG 185 yard (its fence starts in c54_-6)
    r2 = rng(cell, "dg185s")
    fence(m, [
        [(9091.0, -2800.0), (9091.0, -2845.9)],               # W
        [(9175.0, -2800.0), (9175.0, -2845.9)],               # E
        [(9091.0, -2845.9), (9124.0, -2845.9)],               # S, west of the gate
        [(9128.0, -2845.9), (9175.0, -2845.9)],               # S, east of the gate
    ], h=1.8, r=r2)
    zs = float(ground(9126.0, -2845.9))
    gate_leaf(m, (9124.1, -2845.9), (9126.0, -2845.3), zs, r2)
    gate_leaf(m, (9126.0, -2845.3), (9127.9, -2845.9), zs, r2)
    path(m, [(9126.0, -2845.5), (9126.0, -2812.6)], 3.0, "paving", 0.10)      # S gate -> south facade
    path(m, [(9126.0, -2830.0), (9138.0, -2831.5), (9148.0, -2832.5)], 1.8, "gravel", 0.08)
    sandbox(m, 9148.0, -2826.0)
    bed(m, 9121.6, -2844.6, 9124.0, -2842.6, r2)
    bed(m, 9128.0, -2844.6, 9130.4, -2842.6, r2)
    for px, py, rad in ((9156.0, -2832.0, 2.6), (9163.0, -2826.0, 2.4), (9150.0, -2840.0, 2.8)):
        _patch(m, px, py, rad)

def place(cell):
    # playground in the south strip
    yield "furniture/swing", 9104.0, -2932.0, float(ground(9104.0, -2932.0)) + 0.08, 25, 1.0
    yield "furniture/slide", 9113.0, -2941.0, float(ground(9113.0, -2941.0)) + 0.08, 200, 1.0
    yield "furniture/climbing_frame", 9121.0, -2931.0, float(ground(9121.0, -2931.0)) + 0.08, 110, 1.0
    # benches and tables
    yield "furniture/bench", 9135.5, -2856.0, float(ground(9135.5, -2856.0)) + 0.11, 180, 1.0
    yield "furniture/bench", 9149.0, -2863.0, float(ground(9149.0, -2863.0)) + 0.07, 160, 1.0
    yield "furniture/bench", 9112.0, -2936.0, float(ground(9112.0, -2936.0)) + 0.07, 20, 1.0
    yield "furniture/picnic_table", 9171.0, -2872.0, float(ground(9171.0, -2872.0)) + 0.07, 15, 1.0
    yield "furniture/picnic_table", 9150.0, -2908.0, float(ground(9150.0, -2908.0)) + 0.07, 80, 1.0
    # bins by the gates
    yield "furniture/bin_steel", 9126.0, -2855.0, float(ground(9126.0, -2855.0)) + 0.11, 0, 1.0
    yield "furniture/bin_steel", 9166.5, -2936.5, float(ground(9166.5, -2936.5)) + 0.07, 0, 1.0
    # DG 185 playground in the south strip (its fence starts in c54_-6)
    yield "furniture/swing", 9156.0, -2832.0, float(ground(9156.0, -2832.0)) + 0.08, 25, 1.0
    yield "furniture/slide", 9163.0, -2826.0, float(ground(9163.0, -2826.0)) + 0.08, 200, 1.0
    yield "furniture/climbing_frame", 9150.0, -2840.0, float(ground(9150.0, -2840.0)) + 0.08, 110, 1.0
    yield "furniture/bench", 9144.0, -2842.5, float(ground(9144.0, -2842.5)) + 0.07, 60, 1.0
    yield "furniture/bench", 9166.0, -2830.0, float(ground(9166.0, -2830.0)) + 0.07, 250, 1.0
    yield "furniture/picnic_table", 9160.0, -2841.0, float(ground(9160.0, -2841.0)) + 0.07, 20, 1.0
    yield "furniture/bin_steel", 9124.5, -2843.0, float(ground(9124.5, -2843.0)) + 0.07, 0, 1.0
    yield "furniture/bin_steel", 9127.5, -2814.0, float(ground(9127.5, -2814.0)) + 0.07, 0, 1.0
    r3 = rng(cell, "shrubs7s")
    for x in range(9096, 9172, 8):
        if r3.random() < 0.6:
            yield "trees/shrub", x + r3.random() * 2, -2844.3 - r3.random(), float(ground(x, -2844.3)) + 0.06, r3.random() * 360, 0.8 + r3.random() * 0.5
    for y in range(-2804, -2842, 8):
        if r3.random() < 0.6:
            yield "trees/shrub", 9092.6 + r3.random(), y + r3.random() * 2, float(ground(9092.6, y)) + 0.06, r3.random() * 360, 0.8 + r3.random() * 0.5
    # shrubs along the north fence inside
    r = rng(cell, "shrubs")
    for x in range(9092, 9180, 7):
        if r.random() < 0.75:
            yield "trees/shrub", x + r.random() * 2, -2855.6 - r.random(), float(ground(x, -2855.6)) + 0.06, r.random() * 360, 0.8 + r.random() * 0.5