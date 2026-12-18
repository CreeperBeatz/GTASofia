"""Софийски арсенал — Музей на съвременното изкуство, бул. Черни връх 2.

The old military arsenal of Sofia, now the National Gallery museum of
contemporary art: a long two-storey ochre plaster building (28.9 x 16.5 m
footprint, eaves 6.2 m) with a wing to the north-north-east, under a low
hipped tile roof. Modelled from the OSM outline:

  - stone plinth band, sun-faded ochre plaster walls, white string course
    between the floors and a pale cornice under the eaves;
  - two floors of tall regular windows (1.45 m wide, 3.3 m bays) with white
    frames and stone sills, cut as real openings with reveals;
  - the entrance on the wing's east face (where the museum POI sits): stone
    surround, recessed door, slab canopy on two struts, and a dark plate with
    "МУЗЕЙ НА / СЪВРЕМЕННОТО ИЗКУСТВО" in light block letters;
  - "СОФИЙСКИ АРСЕНАЛ" in dark block letters on the long south-west facade,
    in the band between the two window rows;
  - hipped roof, muted red-brown tile, gutters and ridge covers at lod 0.

Colours are muted (faded ochre, grey stone, dusty tile). Params: none.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon
from ks import Wall, Opening
from parts.windows import window, GLASS

WALL = "#c9b183"       # sun-faded ochre plaster
STONE = "#a89e88"      # plinth, door surround
TRIM = "#d9cfb2"       # string course, cornice
TILE = "#7d4d40"       # hipped roof tile, dusty terracotta
PLATE = "#3a3d42"      # entrance name plate
LETTER_D = "#3d4046"   # facade name letters, dark on plaster
LETTER_L = "#e9e5da"   # plate letters, light on dark plate
DOOR = "#4a3b2f"       # door leaf, wood

MAIN_SIGN = "СОФИЙСКИ АРСЕНАЛ"
PLATE_L1 = "МУЗЕЙ НА"
PLATE_L2 = "СЪВРЕМЕННОТО ИЗКУСТВО"

# vertical layout, metres above b.z0 (ground zg sits at ~0.53 here)
PLIN0, PLIN1 = .30, 1.43          # plinth band
W1V, W1H = 1.50, 1.90             # floor-1 windows
STR0, STR1 = 3.50, 3.70           # string course
SIGN_V, SIGN_H = 3.92, .62        # facade name band
W2V, W2H = 4.85, 1.40             # floor-2 windows
BAY = 3.3
WW = 1.45

# --------------------------------------------------------------- block letters
# 5 x 7 grid, one glyph = list of quads (x0,y0,x1,y1) or [(x,y),...]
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


# --------------------------------------------------------------- hipped roof
# One plane per outline edge, z + t*(OV - distance out of the eave line); the roof
# surface is the lower envelope, each face is its exact region (Q clipped by one
# half-plane per rival plane, and by its own slab {e <= OV} so no infinite eave
# line can make a face sink below the wall top on this non-convex plan).  The
# outline splits into two convex parts - the long box B C D E and the entrance
# pavilion F G H A whose base A-F lies on the box's long edge - and each is
# hipped on its own; they meet in a short valley at the pavilion.
T = math.tan(math.radians(28))
OV = .45
SOFFIT = "#8a6f52"


def _clip_half(pts, gx, gy, c):
    """Sutherland-Hodgman: keep the part with gx*x + gy*y <= c."""
    out = []
    k = len(pts)
    for a in range(k):
        p0, p1 = pts[a], pts[(a + 1) % k]
        s0 = gx * p0[0] + gy * p0[1] - c
        s1 = gx * p1[0] + gy * p1[1] - c
        if s0 <= 0.0:
            out.append(p0)
        if (s0 < 0.0) != (s1 < 0.0):
            t = s0 / (s0 - s1)
            out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


def _hip_roof(m, ring, z, inner_n=()):
    """Hipped cap over a convex ring; inner_n: outward normals of edges that face
    the neighbouring part - their side of the eave gets no fascia board."""
    P = Polygon(ring)
    if not P.is_valid:
        P = shapely.make_valid(P)
    Q = P.buffer(OV, join_style=2, mitre_limit=3.)
    if not Q.is_valid:
        Q = shapely.make_valid(Q)
    n = len(ring)
    E = []
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L > .05:
            E.append((dy / L, -dx / L, p[0], p[1]))          # outward normal, point on eave line
    ringq = list(Q.exterior.coords)[:-1]
    for k, (nx, ny, px, py) in enumerate(E):
        pts = ringq
        for j, (mx, my, qx, qy) in enumerate(E):
            if j == k:
                continue
            gx, gy = mx - nx, my - ny
            if abs(gx) < 1e-9 and abs(gy) < 1e-9:
                continue                                    # parallel rivals: no clipping needed
            c = mx * qx + my * qy - nx * px - ny * py
            pts = _clip_half(pts, gx, gy, c)
            if len(pts) < 3:
                break
        pts = _clip_half(pts, nx, ny, nx * px + ny * py + OV)   # own slab: never below z
        if len(pts) < 3:
            continue
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = shapely.make_valid(poly)
        if poly.is_empty or poly.area < .05:
            continue
        zfun = lambda xs, ys, nx=nx, ny=ny, px=px, py=py: z + T * OV - T * (nx * xs + ny * ys - nx * px - ny * py)
        m.shape("roof_tile", poly, zfun, TILE)
    # fascia board hanging from the eave edge (not where the part meets its neighbour)
    for i in range(len(ringq)):
        a, bq = ringq[i], ringq[(i + 1) % len(ringq)]
        dx, dy = bq[0] - a[0], bq[1] - a[1]
        L = math.hypot(dx, dy)
        if L < .05:
            continue
        ox, oy = dy / L, -dx / L
        if any(abs(ox * ix + oy * iy) > .906 for ix, iy in inner_n):   # within ~25 deg
            continue
        wf = Wall((a[0], a[1]), (bq[0], bq[1]), z - .26, z)
        m.wall("wood", wf, color=SOFFIT)


# --------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b.ring]
    vg = zg - z0
    top = z1 - z0
    cor0 = top - .40

    if lod == 2:
        m.prism("flat", ring, z0, z1, top=False, color=WALL)
        m.prism("flat", ring, z1, z1 + .18, top=True, color=TILE)
        return

    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        w = Wall(p, q, z0, z1)
        L = w.L
        if L < 1.2:
            m.wall("plaster", w, color=WALL)
            continue
        # window bays
        nb = max(1, round(L / BAY))
        ww = min(WW, L / nb - .5)
        rects = []
        for k in range(nb):
            u = (k + .5) * L / nb - ww / 2
            if i == 5 and lod < 2 and k == 0:
                continue                      # door bay on the entrance face
            rects.append((u, W1V, ww, W1H))
            rects.append((u, W2V, ww, W2H))
        if lod == 0:
            ops = [Opening(u, v, wd, hh, .16) for u, v, wd, hh in rects]
            if i == 5:
                ops.append(Opening(.90, vg, 1.60, 2.50, .16))
            m.wall("plaster", w, ops, color=WALL)
            for u, v, wd, hh in rects:
                window(m, w, u, v, wd, hh, 0, "white", r)
        else:
            m.wall("plaster", w, color=WALL)
            for u, v, wd, hh in rects:
                m.panel("glass", w, u, v, wd, hh, .02, GLASS)
        # plinth band (split around the door on the entrance face)
        if i == 5:
            m.block("stone", w, 0, PLIN0, .72, PLIN1 - PLIN0, -.02, .05, STONE)
            m.block("stone", w, 2.68, PLIN0, L - 2.68, PLIN1 - PLIN0, -.02, .05, STONE)
        else:
            m.block("stone", w, 0, PLIN0, L, PLIN1 - PLIN0, -.02, .05, STONE)
        m.block("plaster", w, 0, STR0, L, STR1 - STR0, -.02, .07, TRIM)
        m.block("plaster", w, 0, cor0, L, top - cor0, -.02, .12, TRIM)

    # ---- quoins on the box corners, downpipes on the outer walls
    for i in (1, 2, 3):
        w = Wall(ring[i], ring[(i + 1) % n], z0, z1)
        for u in (.10, w.L - .52):
            m.block("stone", w, u, PLIN1, .42, cor0 - PLIN1, -.02, .045, STONE)
    if lod == 0:
        for i, us in ((0, (.55,)), (2, (.90, .90)), (4, (.55,))):
            w = Wall(ring[i], ring[(i + 1) % n], z0, z1)
            for u in us:
                uu = w.L - u if u > w.L / 2 else u
                m.tube("metal_dark", [w.at(uu, PLIN0 + .10, .16), w.at(uu, cor0 - .08, .16)],
                       .055, 6, "#5d6065")

    # ---- facade name on the long south-west face (edge 2)
    w2 = Wall(ring[2], ring[3], z0, z1)
    u0 = (w2.L - text_width(MAIN_SIGN, SIGN_H)) / 2
    block_text(m, w2, u0, SIGN_V, MAIN_SIGN, SIGN_H, LETTER_D, .02, "flat", .10)

    # ---- entrance on edge 5 (wing east face, museum POI)
    w5 = Wall(ring[5], ring[6], z0, z1)
    m.panel("door", w5, .92, vg + .02, 1.56, 2.44, -.06, DOOR)
    m.block("stone", w5, .72, vg, .18, 2.68, -.02, .10, STONE)
    m.block("stone", w5, 2.50, vg, .18, 2.68, -.02, .10, STONE)
    m.block("stone", w5, .72, vg + 2.50, 1.96, .18, -.02, .10, STONE)
    m.block("stone", w5, .55, vg + 2.68, 2.30, .12, -.02, .72, STONE)     # canopy
    m.block("stone", w5, .80, vg - .17, 1.80, .17, .02, .85, STONE)        # entrance steps
    m.block("stone", w5, .68, vg - .34, 2.04, .17, .02, 1.15, STONE)
    if lod == 0:
        for u in (1.05, 2.35):
            m.tube("metal_dark", [w5.at(u, vg + 1.80, .02), w5.at(u, vg + 2.70, .62)],
                   .035, 5, "#54575c")
    # name plate + two lines of letters
    m.block("flat", w5, .10, 3.78, 5.15, .85, -.02, .06, PLATE)
    nx, ny = w5.n
    wl = Wall((w5.p[0] + nx * .08, w5.p[1] + ny * .08),
              (w5.q[0] + nx * .08, w5.q[1] + ny * .08), z0, z1)
    h = .26
    block_text(m, wl, (w5.L - text_width(PLATE_L1, h)) / 2, 4.25, PLATE_L1, h, LETTER_L, .0, "flat", .06)
    block_text(m, wl, (w5.L - text_width(PLATE_L2, h)) / 2, 3.83, PLATE_L2, h, LETTER_L, .0, "flat", .06)

    # ---- hipped tile roof: long box + entrance pavilion, meeting at the box edge
    main_ring = [ring[i] for i in (1, 2, 3, 4)]              # B C D E
    wing_ring = [ring[i] for i in (5, 6, 7, 0)]              # F G H A
    p, q = main_ring[3], main_ring[0]                        # E -> B
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    n_eb = ((q[1] - p[1]) / L, -(q[0] - p[0]) / L)
    p, q = wing_ring[3], wing_ring[0]                        # A -> F
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    n_af = ((q[1] - p[1]) / L, -(q[0] - p[0]) / L)
    _hip_roof(m, main_ring, z1, inner_n=(n_eb,))
    _hip_roof(m, wing_ring, z1, inner_n=(n_af,))
    # raised ridge cover along the long roof (hips meet exactly at its ends)
    C, Dv, Bv = np.array(ring[2]), np.array(ring[3]), np.array(ring[1])
    uax = Dv - C
    uax = uax / np.linalg.norm(uax)
    iax = np.array([-uax[1], uax[0]])                          # inward normal of C->D
    Wd = float((Bv - C) @ iax)                                 # box width
    rl = float(np.linalg.norm(Dv - C)) - Wd                    # ridge length
    rm = (C + Dv) / 2 + iax * (Wd / 2)
    m.box("roof_tile", (rm[0], rm[1], z1 + T * (OV + Wd / 2) + .08),
          (rl, .34, .30), rot=math.degrees(math.atan2(uax[1], uax[0])), color=TILE)
    # wood soffit closing the whole roof from below, at wall-top level
    Qf = Polygon(ring).buffer(OV, join_style=2, mitre_limit=3.)
    if not Qf.is_valid:
        Qf = shapely.make_valid(Qf)
    m.shape("wood", Qf, z1, SOFFIT, up=False)