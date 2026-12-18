"""c13_29 — streets and courtyards, Kukush / DG 52 "Ilindenche" block.

What is here that the map data does not build:
  * the chain-link fence of the kindergarten yard (area w851605279) with its
    gate where the service road w155039778 crosses the west edge,
  * the paved entrance pad + connector in front of the porch and the
    "детска градина" sign board beside it,
  * the sand playground east of the building with its equipment,
  * the yard fence of the village house w166920055 with a gate and a worn
    path to the service road,
  * the shed yard m2083624350: container, trash bags, worn path.

Standalone file: the fence / path helpers are copied from gen/ground/barriers.py
(no imports between gen/cells files).  All heights from ground(x, y); nothing
stands in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng
from ks import roads as R
from signs import sign_uv

# ---------------------------------------------------------------- constants
KINDER = [(831.2, 4340.2), (803.9, 4268.3), (822.8, 4260.3),
          (828.7, 4245.8), (946.5, 4295.0), (944.0, 4300.4)]   # area w851605279
FENCE_H = 2.0                     # kindergarten fence, chain-link
GATE_C = (805.6, 4272.9)          # where service road w155039778 crosses the west edge
GATE_W = 5.0                      # ... opening wide enough for it (4 m road)
PORCH = (835.05, 4310.6)          # entrance on ring edge 21, faces (-0.65, 0.76)
PORCH_N = (-0.649, 0.762)
PORCH_T = (0.762, 0.649)
PLAY = (893.0, 4296.0)            # playground centre, east of the building

METAL = "#7d8388"
METAL_D = "#666c72"
CONCRETE = "#b2aea5"
WOOD = "#98826a"
SAND_TINT = "#e8e2d2"


# ---------------------------------------------------------------- helpers (copied from gen/ground/barriers.py)
def _resample(pts, step):
    P = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return np.asarray(P)


def _gz(P):
    return np.asarray(ground(P[:, 0], P[:, 1]), dtype=float)


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _post(m, mat, x, y, zb, h, s=0.07, color=None, seen=None):
    if seen is not None and any(abs(x - q[0]) < 0.25 and abs(y - q[1]) < 0.25 for q in seen):
        return
    if seen is not None: seen.append((x, y))
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


def _mesh(m, P, z, h, lod, r, seen=None):
    """Chain-link: posts every 3 m, top rail, one X of thin strips per sub-panel."""
    if lod:
        _faces(m, "flat", P, z, 0, h, "#8b9095")
        return
    col = METAL
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    L = s[-1]
    if L < 0.3: return

    def at(u):
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        return np.array([P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t, P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t,
                         z[i] + (z[i + 1] - z[i]) * t])
    n = max(2, int(round(L / 3.0)) + 1)
    for k in np.linspace(0, L, n):
        p = at(k)
        _post(m, "metal", p[0], p[1], p[2] - 0.1, h + 0.1, 0.06, col, seen)
    _faces(m, "metal", P, z, h - 0.03, h + 0.03, col)
    sub = 0.3 if L < 40 else 0.45 if L < 100 else 0.6
    ns = max(1, int(round(L / sub)))
    for k in range(ns):
        a0, a1 = at(L * k / ns), at(L * (k + 1) / ns)
        A = np.array([a0[0], a0[1], a0[2] + 0.08]); B = np.array([a1[0], a1[1], a1[2] + h - 0.04])
        C = np.array([a1[0], a1[1], a1[2] + 0.08]); Dp = np.array([a0[0], a0[1], a0[2] + h - 0.04])
        for (E, F) in ((A, B), (Dp, C)):
            d3 = F - E; l3 = np.linalg.norm(d3)
            if l3 < 1e-6: continue
            t2 = np.array([d3[0], d3[1], 0.0]); t2 /= np.linalg.norm(t2) or 1
            npl = np.array([-t2[1], t2[0], 0.0])
            perp = np.cross(npl, d3 / l3) * 0.015
            _ds(m, "metal_dark", tuple(E - perp), tuple(F - perp), tuple(F + perp), tuple(E + perp), "#82888e")


def _run(m, pts, h, lod, r, kind="mesh", seen=None):
    """One fence run along pts (2 D): resample, follow terrain, build."""
    P = _resample(pts, 2.5 if not lod else 8.0)
    z = _gz(P)
    if kind == "mesh":
        _mesh(m, P, z, h, lod, r, seen)
    elif kind == "picket":
        if lod:
            _faces(m, "flat", P, z, 0, h, "#8fae94"); return
        col = "#79a988"
        _faces(m, "wood", P, z, -0.15, 0.12, CONCRETE)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        L = s[-1]; n = max(1, int(L / 0.24))
        for k in range(n + 1):
            u = L * k / n
            i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
            t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
            x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
            zz = z[i] + (z[i + 1] - z[i]) * t
            dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
            L2 = math.hypot(dx, dy) or 1; hw = 0.062
            nx, ny = -dy / L2 * hw, dx / L2 * hw
            _ds(m, "wood", (x - nx, y - ny, zz + 0.1), (x + nx, y + ny, zz + 0.1),
                (x + nx, y + ny, zz + h), (x - nx, y - ny, zz + h), col)
        _faces(m, "wood", P, z, h * 0.35, h * 0.35 + 0.09, "#6f5f4c")
        _faces(m, "wood", P, z, h * 0.8, h * 0.8 + 0.09, "#6f5f4c")
    elif kind == "bars":
        if lod:
            _faces(m, "flat", P, z, 0, h, "#84898e"); return
        hb = 0.4
        _faces(m, "concrete", P, z, -0.2, hb, CONCRETE)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        L = s[-1]
        n = max(2, int(round(L / 5.0)) + 1)
        for k in np.linspace(0, L, n):
            i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
            t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
            x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
            zz = z[i] + (z[i + 1] - z[i]) * t
            _post(m, "metal", x, y, zz + hb, h - hb, 0.08, METAL_D)
        nb = max(1, int(L / 0.34))
        for k in range(nb + 1):
            u = L * k / nb
            i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
            t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
            x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
            zz = z[i] + (z[i + 1] - z[i]) * t + hb
            dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
            L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.025, dx / L2 * 0.025
            _ds(m, "metal", (x - nx, y - ny, zz), (x + nx, y + ny, zz), (x + nx, y + ny, zz + h - hb), (x - nx, y - ny, zz + h - hb), METAL)
        _faces(m, "metal", P, z, h - 0.04, h + 0.01, METAL_D)


def _gap_sub(pts, a, b):
    """Polyline pts between arc lengths a..b (original vertices kept when inside)."""
    P = np.asarray(pts, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    def at(u):
        u = min(max(u, s[0]), s[-1])
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        return (P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t, P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t)
    out = [at(a)]
    for i in range(1, len(P) - 1):
        if a < s[i] < b: out.append(tuple(P[i]))
    out.append(at(b))
    res = [out[0]]
    for p in out[1:]:
        if math.dist(res[-1], p) > 1e-6: res.append(p)
    return res


def _leaf(m, x, y, z, ang, w, h=1.5, col="#4d545a"):
    """One gate leaf standing at ang, folded back (frame + 4 bars)."""
    c, s = math.cos(ang), math.sin(ang)
    def pt(u, v, n=0.0):
        return (x + u * c - n * s, y + u * s + n * c, z + v)
    _ds(m, "metal", pt(0, 0.1), pt(w, 0.1), pt(w, 0.18), pt(0, 0.18), col)
    _ds(m, "metal", pt(0, h - 0.08), pt(w, h - 0.08), pt(w, h), pt(0, h), col)
    _ds(m, "metal", pt(0, 0.1), pt(0.05, 0.1), pt(0.05, h), pt(0, h), col)
    _ds(m, "metal", pt(w - 0.05, 0.1), pt(w, 0.1), pt(w, h), pt(w - 0.05, h), col)
    for k in range(1, 5):
        u = w * k / 5
        _ds(m, "metal", pt(u, 0.18), pt(u + 0.04, 0.18), pt(u + 0.04, h - 0.08), pt(u, h - 0.08), col)


def _worn(m, pts, width=1.6, dz=0.09):
    """Worn dirt path: gravel ribbon a few cm above the grass."""
    m.ribbon("gravel", pts, width, lambda xs, ys: ground(xs, ys) + dz, color="#dcd8d0")


# ---------------------------------------------------------------- the kindergarten yard
def _kindergarten(cell, m, lod):
    r = rng(cell, "kinder")
    ring = KINDER
    # west edge B->A carries the gate; split it around the opening
    B, A = np.asarray(ring[0]), np.asarray(ring[1])
    e = A - B; L = math.hypot(*e); u = e / L
    gc = np.asarray(GATE_C)
    t = float((gc - B) @ u)
    g0, g1 = t - GATE_W / 2 - 0.12, t + GATE_W / 2 + 0.12      # fence stops clear of the gate posts
    seen = []
    runs = []
    if g0 > 0.3: runs.append(_gap_sub([B, A], 0.0, g0))
    if g1 < L - 0.3: runs.append(_gap_sub([B, A], g1, L))
    for k in range(1, len(ring)):
        runs.append([ring[k], ring[(k + 1) % len(ring)]])
    for run in runs:
        _run(m, run, FENCE_H, lod, r, "mesh", seen)
    # gate: posts at the opening + two leaves folded back outside the fence
    z = ground(*GATE_C)
    ang = math.atan2(u[1], u[0])
    for sgn in (-1, 1):
        px, py = GATE_C[0] + u[0] * sgn * GATE_W / 2, GATE_C[1] + u[1] * sgn * GATE_W / 2
        _post(m, "concrete", px, py, ground(px, py) - 0.1, FENCE_H + 0.15, 0.12, CONCRETE, seen)
        if not lod:
            _leaf(m, px, py, ground(px, py), ang + sgn * math.radians(95), GATE_W / 2 - 0.1, 1.7)
    # paved entrance pad in front of the porch + connector to the service road
    if not lod:
        p0 = np.asarray(PORCH); tvec = np.asarray(PORCH_T); nvec = np.asarray(PORCH_N)
        c = [p0 - tvec * 3.2, p0 + tvec * 3.2, p0 + tvec * 3.2 + nvec * 2.2, p0 - tvec * 3.2 + nvec * 2.2]
        pad = Polygon([(q[0], q[1]) for q in c])
        a0 = np.array([832.5, 4310.5]); a1 = np.array([835.8, 4312.6])
        ax = (a1 - a0) / np.linalg.norm(a1 - a0); nx = np.array([-ax[1], ax[0]])
        conn = Polygon([tuple(a0 + nx * 1.1), tuple(a1 + nx * 1.1), tuple(a1 - nx * 1.1), tuple(a0 - nx * 1.1)])
        m.drape("paving", shapely.union_all([pad, conn]), 0.13, step=1.0)
        # sign board beside the pad, facing the arriving road like the porch
        wx, wy = PORCH_T                      # board width axis
        nx, ny = PORCH_N                      # board normal (outwards)
        sx, sy = PORCH[0] - wx * 4.6, PORCH[1] - wy * 4.6
        sz = ground(sx, sy)
        for s in (-0.75, 0.75):
            _post(m, "metal", sx + wx * s, sy + wy * s, sz - 0.05, 1.85, 0.05, METAL_D)
        z0, z1 = sz + 1.0, sz + 1.8
        uv = sign_uv("детска градина")
        m.quad("sign", (sx + wx * 0.85, sy + wy * 0.85, z0), (sx - wx * 0.85, sy - wy * 0.85, z0),
               (sx - wx * 0.85, sy - wy * 0.85, z1), (sx + wx * 0.85, sy + wy * 0.85, z1), uv=uv)
        m.box("metal", (sx - nx * 0.05, sy - ny * 0.05, sz + 1.4), (0.06, 1.76, 0.84),
              math.degrees(math.atan2(ny, nx)), "#8f9498", bottom=False)
    # sand playground + a bench and bin at its edge
    if not lod:
        ell = affinity.scale(Point(PLAY[0], PLAY[1]).buffer(1.0, quad_segs=14), xfact=9.0, yfact=6.5, origin="center")
        m.drape("sand", ell, 0.16, step=1.5, color=SAND_TINT)   # above every grass layer (dry core sits at .115)


# ---------------------------------------------------------------- shed yard
def _shed_yard(cell, m, lod):
    if lod: return
    r = rng(cell, "shed_yard")
    _worn(m, [(842.0, 4350.0), (846.0, 4352.5), (849.0, 4355.0)], 1.6)


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    if cell != "c13_29": return
    try:
        _kindergarten(cell, m, lod)
    except Exception as e:
        m.notes.append(f"{cell}: kinder: {type(e).__name__}: {e}")
    try:
        _shed_yard(cell, m, lod)
    except Exception as e:
        m.notes.append(f"{cell}: shed: {type(e).__name__}: {e}")


def place(cell):
    if cell != "c13_29": return
    g = ground
    yield "furniture/swing", 888.0, 4293.5, g(888.0, 4293.5) + 0.16, 30, 1.0
    yield "furniture/slide", 897.0, 4298.0, g(897.0, 4298.0) + 0.16, 210, 1.0
    yield "furniture/climbing_frame", 891.0, 4301.0, g(891.0, 4301.0) + 0.16, 120, 1.0
    yield "furniture/seesaw", 896.5, 4292.5, g(896.5, 4292.5) + 0.16, 60, 1.0
    yield "furniture/bench", 885.0, 4290.5, g(885.0, 4290.5) + 0.16, 150, 1.0
    yield "furniture/bin_steel", 889.5, 4291.5, g(889.5, 4291.5) + 0.16, 0, 1.0
    yield "furniture/bench", 830.0, 4308.6, g(830.0, 4308.6) + 0.13, -35, 1.0
    yield "furniture/bin_steel", 832.6, 4308.2, g(832.6, 4308.2) + 0.13, 0, 1.0
    yield "furniture/container", 836.0, 4340.5, g(836.0, 4340.5), 15, 1.0
    yield "furniture/trashbag", 838.6, 4341.6, g(838.6, 4341.6), 0, 1.0
    yield "furniture/trashbag", 834.2, 4341.0, g(834.2, 4341.0), 0, 1.0