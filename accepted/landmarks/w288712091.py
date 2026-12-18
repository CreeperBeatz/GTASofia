"""Водна кула (Water tower), ул. Галичица, Lozenets, Sofia.

A slender reinforced-concrete water tower (OSM height 27 m, round footprint
d ~ 8.95 m) standing by the road Галичица / Плачковица. Soviet-era service
tower, modelled as a turned solid:

  - base plinth r 4.55 from b.z0 to z0+0.86, podium r 4.42 with a cornice
    ring to z0+5.06;
  - tapering shaft r 3.55 -> 3.15 (z0+5.06 .. z0+19.11), belt course, then a
    corbelled flare out to the tank r 4.35;
  - tank cylinder (z0+22.01 .. z0+26.01) with a band and a top cornice;
  - shallow conical cap in dark metal up to b.z1;
  - stone portal on the Галичица side (average normal of the closest edges):
    two jambs + lintel protruding 0.30, flush metal door leaf, a concrete step
    and "ВОДНА КУЛА" in dark block letters on the lintel face;
  - six small vent boxes high on the tank at lod 0.

Colours are muted: weathered concrete, dark metal cap, pale stone portal.
Params: none (fixed colours).
"""
import math
import numpy as np
from ks import Wall

CONCRETE = "#a79f8f"      # weathered concrete, podium + shaft + tank
BASE = "#9a9280"          # plinth / step, a shade darker
STONE = "#cfc7b5"         # portal jambs, lintel
METAL = "#4b4e53"         # conical cap
DOORM = "#42454a"         # door leaf, vents
LETTER = "#3f4248"        # sign letters on the lintel

# --------------------------------------------------------------- block letters
# 5 x 7 grid, one glyph = list of quads (x0,y0,x1,y1) or [(x,y),...] ccw-ish
GLYPHS = {
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (0, 6, 5, 7), (4, 4.2, 5, 6.2), (0, 3.2, 5, 4.2), (4, 0.9, 5, 3.2), (0, 0, 5, 1)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 3.2, 4.2, 4.2), (0, 0, 5, 1)],
    "З": [(0.6, 6.1, 4.4, 7.0), (3.5, 3.7, 4.5, 6.1), (1.5, 3.1, 4.5, 4.1), (3.5, 0.9, 4.5, 3.1),
          (0.6, 0.0, 4.4, 0.9), (0.5, 4.9, 1.5, 6.1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.9, 0.0), (2.0, 0.0), (4.1, 7.0), (3.0, 7.0)]],
    "Й": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.9, 0.0), (2.0, 0.0), (4.1, 7.0), (3.0, 7.0)],
          [(1.05, 8.05), (1.75, 8.05), (2.6, 7.35), (1.9, 7.35)],
          [(3.95, 8.05), (3.25, 8.05), (2.4, 7.35), (3.1, 7.35)]],
    "К": [(0, 0, 1, 7), [(0.7, 3.2), (1.55, 2.8), (4.95, 6.45), (4.2, 7.0)],
          [(0.7, 3.8), (1.55, 4.2), (4.95, 0.55), (4.2, 0.0)]],
    "Л": [(0, 6, 5, 7), [(0, 0), (1.2, 0), (1.2, 6), (0.15, 6)], [(3.8, 0), (5, 0), (4.85, 6), (3.8, 6)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.05, 6.55), (0.95, 6.95), (2.95, 3.45), (2.05, 3.05)],
          [(4.95, 6.55), (4.05, 6.95), (2.05, 3.45), (2.95, 3.05)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3.1, 4, 4.1)],
    "О": [(0, 1, 1, 6), (4, 1, 5, 6), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (0, 6, 4.6, 7), (3.6, 3.5, 4.6, 6.2), (0, 3.5, 4.6, 4.5)],
    "С": [(0.4, 6.1, 4.6, 7.0), (0, 0.8, 1, 6.2), (0.4, 0.0, 4.6, 0.9)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.1, 7), (2.5, 3.4), (2.0, 3.4)],
          [(3.9, 7), (5, 7), (3.0, 3.4), (2.5, 3.4)], (2.0, 0, 3.0, 3.4)],
    "Ф": [(2.1, -0.2, 2.9, 7.2), (0, 1.2, 1, 5.8), (0, 4.9, 2.1, 5.9), (0, 1.1, 2.1, 2.1),
          (4, 1.2, 5, 5.8), (2.9, 4.9, 5, 5.9), (2.9, 1.1, 5, 2.1)],
    "Ъ": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 3.2, 4, 4.2)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# --------------------------------------------------------------- tower profile
# (radius, height above b.z0); b.z1 - b.z0 = 27.51 for this building
BODY = [(0, 0), (4.55, 0), (4.55, .86), (4.42, .86), (4.42, 4.71), (4.62, 4.71), (4.62, 5.06),
        (3.55, 5.06), (3.15, 19.11), (3.50, 19.11), (3.50, 19.51), (3.20, 19.51),
        (4.35, 22.01), (4.35, 23.81), (4.52, 23.81), (4.52, 24.16), (4.35, 24.16),
        (4.35, 26.01), (4.55, 26.01), (4.55, 26.36)]
CAP = [(4.55, 26.36), (.12, 27.51), (0, 27.51)]
BODY2 = [(0, 0), (4.55, 0), (4.55, .86), (4.42, .86), (4.42, 4.71), (4.62, 5.06),
         (3.15, 19.11), (4.35, 22.01), (4.55, 26.36)]
CAP2 = [(4.55, 26.36), (0, 27.51)]

SIGN = "ВОДНА КУЛА"


def _portal_dir(b):
    """Unit vector towards the street: average normal of the closest edges."""
    es = [e for e in b["edges"] if e.get("road_dist") is not None]
    if not es:
        return 0.0, -1.0
    dmin = min(e["road_dist"] for e in es)
    vs = [e["normal"] for e in es if e["road_dist"] <= dmin + 1e-6]
    x = sum(v[0] for v in vs)
    y = sum(v[1] for v in vs)
    L = math.hypot(x, y) or 1.0
    return x / L, y / L


def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    cx, cy = b["centre"]
    if lod == 2:
        m.revolve("flat", BODY2, (cx, cy, z0), sides=12, color=CONCRETE)
        m.revolve("flat", CAP2, (cx, cy, z0), sides=12, color=METAL)
        return
    sides = 32 if lod == 0 else 16
    m.revolve("concrete", BODY, (cx, cy, z0), sides=sides, color=CONCRETE)
    m.revolve("metal_dark", CAP, (cx, cy, z0), sides=sides, color=METAL)

    # ---- stone portal on the street side
    nx, ny = _portal_dir(b)
    tx, ty = -ny, nx
    rot = math.degrees(math.atan2(ny, nx)) - 90.0
    vg = zg - z0                                     # ground in b.z0 frame
    at = lambda rad, off, z: (cx + nx * rad + tx * off, cy + ny * rad + ty * off, z)
    # jambs + lintel: back face buried 0.40 in the curved podium, front 0.30 out
    for s in (-1, 1):
        m.box("stone", at(4.37, s * 1.425, z0 + vg + 1.65), (.55, .70, 3.30), rot=rot, color=STONE)
    m.box("stone", at(4.37, 0, z0 + vg + 2.75 + .275), (3.40, .70, .55), rot=rot, color=STONE)
    # step
    m.box("concrete", at(4.52, 0, z0 + .41), (2.90, .60, .22), rot=rot, color=BASE)
    # metal door leaf: flat panel just clear of the curved podium face, edges buried in the jambs
    w_d = Wall((cx - tx * 1.25, cy - ty * 1.25), (cx + tx * 1.25, cy + ty * 1.25), z0, z1)
    m.panel("metal_dark", w_d, 0, vg + .02, 2.50, 2.68, 4.57, DOORM)
    # name letters on the lintel face (2 cm clear of it)
    w_l = Wall((cx + nx * 4.74 - tx * 1.55, cy + ny * 4.74 - ty * 1.55),
               (cx + nx * 4.74 + tx * 1.55, cy + ny * 4.74 + ty * 1.55), z0, z1)
    h = .34
    u0 = (3.10 - text_width(SIGN, h)) / 2
    block_text(m, w_l, u0, vg + 2.85, SIGN, h, LETTER, .0, "flat", .10)

    if lod == 0:
        # six small vents high on the tank, away from the portal
        th = math.atan2(ny, nx)
        for k in range(6):
            a = th + (k + .5) * math.pi / 3
            ax, ay = math.cos(a), math.sin(a)
            m.box("metal_dark", (cx + ax * 4.35, cy + ay * 4.35, z0 + 24.85),
                  (.50, .10, .50), rot=math.degrees(a) - 90.0, color="#54575c")