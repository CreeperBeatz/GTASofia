"""Antim Tower, 2 Krasna Gora str. (landmark w155039773, cell c12_30).

The 70.9 m / 20-floor glass office tower of the Kukush 2 campus: a long thin
box (42.8 m along the street, 17.1 m deep) in a dusty blue-grey curtain wall
with aluminium mullions and spandrel bands, a street-side glass entrance with
canopy and steps, a dark crown band under a 1.1 m parapet, roof plant with a
mast, and the name in white letters on a dark board above the entrance.

Params: wall_color (glass), wall_color2 (frames), accent (letters),
roof_color (deck), sign (text).
"""
import math
import numpy as np
from ks import Wall, ground

# ---- geometry (m) -------------------------------------------------------
GH = 3.95                     # ground-floor storey height
BAY = 1.5                     # curtain-wall bay width
MULL_W, MULL_D = 0.10, 0.09   # mullion width / projection
BAND_UP, BAND_DN = 0.85, 0.35 # spandrel band above / below the slab line
PH = 1.35                     # parapet height (tall enough to read from above)
CROWN = 1.6                   # dark crown band under the parapet
# entrance vestibule (street edge):
VW, VH, VD = 6.4, 3.4, 1.7
# name sign:
SH, SBH = 1.5, 2.3            # letter height / board height

# ---- colours (muted, dusty) --------------------------------------------
C_GLASS = (0.560, 0.650, 0.695)   # blue-grey vision glass
C_DARK  = (0.300, 0.365, 0.405)   # ground-floor / vestibule glass
C_FR    = (0.590, 0.615, 0.635)   # light aluminium mullions (catch the light)
C_BAND  = (0.310, 0.340, 0.360)   # spandrels + crown
C_BOARD = (0.180, 0.205, 0.220)   # sign board
C_CONC  = (0.600, 0.585, 0.560)   # landing, steps, canopy, parapet
C_DECK  = (0.315, 0.315, 0.320)   # dark roof membrane
C_PLANT = (0.470, 0.480, 0.490)   # stair enclosure / plant penthouse
C_AHU   = (0.440, 0.455, 0.465)   # roof plant
C_STONE = (0.300, 0.292, 0.288)   # granite plinth at the ground floor
C_MET   = (0.290, 0.320, 0.345)   # metal cap / mast
C_LET   = (0.920, 0.930, 0.940)   # sign letters


def _shade(c, k):
    return (min(1.0, c[0] * k), min(1.0, c[1] * k), min(1.0, c[2] * k))


# ---- block letters (Latin, 5x7 grid, strokes never overlap) -------------
GLYPHS = {
    "A": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2.3, 7), (4, 0), (2.7, 0)]],
    "T": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "I": [(2, 0, 3, 7)],
    "M": [(0, 0, 1, 7), (4, 0, 5, 7),
          [(1, 7), (2.5, 3.0), (4, 7), (3.15, 7), (2.5, 4.6), (1.85, 7)]],
    "O": [(0, 1, 1, 6), (4, 1, 5, 6), (0, 6, 5, 7), (0, 0, 5, 1)],
    "W": [[(0, 7), (0.8, 7), (1.642, 1.864), (2.1, 3.6), (2.9, 3.6),
           (3.357, 1.869), (4.2, 7), (5, 7), (3.85, 0), (3.05, 0),
           (2.5, 2.08), (1.95, 0), (1.15, 0)]],
    "R": [(0, 0, 1, 7), (1, 6, 4, 7), (4, 3.4, 5, 7), (1, 3, 4, 4),
          (4, 1.8, 5, 3.4), (3, 0, 4, 1.8)],
    "E": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.2, 4), (1, 0, 5, 1)],
    " ": None,
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Extrude a polygon given in wall coords (u, v) from n0 to n1 out."""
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


def _entrance_edge(b, ring):
    """Edge with the smallest road_dist among the free ones; fallback longest."""
    best, bl = None, 1e9
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        e = b["edges"][i]
        L = math.dist(p, q)
        if e["party"] < 0.5 and e.get("road_dist", 99) < 25 and e.get("road_dist", 99) < bl:
            best, bl = i, e["road_dist"]
    if best is None:
        best = max(range(len(ring)), key=lambda i: math.dist(ring[i], ring[(i + 1) % len(ring)]))
    return best


def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b.ring]
    lv = b["levels"]
    glass = P.get("wall_color") or C_GLASS
    frame = P.get("wall_color2") or C_FR
    letter = P.get("accent") or C_LET
    deck = P.get("roof_color") or C_DECK
    text = P.get("sign") or "ANTIM TOWER"
    u = (z1 - zg - GH) / (lv - 2)          # upper floor height
    lvz = [zg + GH + j * u for j in range(lv - 1)]   # slab lines, j = 0..lv-2

    # ------------------------------------------------------------ LOD 2
    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top=True, color=glass, top_color=deck)
        return

    ei = _entrance_edge(b, ring)
    walls = [Wall(p, q, z0, z1) for p, q in zip(ring, ring[1:] + ring[:1])]
    tw = text_width(text, SH)
    if tw > walls[ei].L - 3.0:             # sign does not fit -> longest wall
        ei = max(range(len(ring)), key=lambda i: walls[i].L)

    for i, w in enumerate(walls):
        L = w.L
        nv = max(1, int(round(L / BAY)))
        bw = L / nv
        # base curtain wall (also below ground: keeps the mesh on b.z0)
        m.wall("glass_curtain", w, color=glass)
        # ground floor: dark shopfront glass
        m.panel("glass", w, 0, zg - z0, L, GH - BAND_DN, 0.05, C_DARK)
        # granite plinth + pilasters: the base must read as a lobby, not grid
        m.block("concrete_panel", w, 0, zg - z0, L, 0.72, 0.05, 0.14, C_STONE)
        npl = max(2, int(round(L / 4.6)))
        for k in range(npl + 1):
            m.block("concrete_panel", w, k * L / npl - 0.28, zg - z0,
                    0.56, GH - 0.55, 0.05, 0.13, _shade(C_STONE, 1.12))
        m.block("concrete_panel", w, 0, zg + GH - 0.72 - z0, L, 0.17,
                0.05, 0.10, _shade(C_STONE, 0.9))
        if lod == 1:
            # slab bands + crown as flat panels, mullions as strips
            for j, zj in enumerate(lvz):
                m.panel("metal_dark", w, 0, zj - z0 - BAND_DN, L,
                        BAND_UP + BAND_DN, 0.05, _shade(C_BAND, 0.94 + 0.012 * (j * 7 % 5)))
            m.panel("metal_dark", w, 0, z1 - CROWN - z0, L, CROWN, 0.05, C_BAND)
            for k in range(nv + 1):
                m.panel("metal_dark", w, k * bw - MULL_W / 2, zg - z0,
                        MULL_W, z1 - zg, 0.07, frame)
            m.block("concrete", w, 0, z1 - z0, L, PH, 0.02, 0.24,
                    _shade(C_CONC, 0.95))
            continue
        # ---- lod 0: bays, mullions, spandrels, per-panel glass tones
        for j, zj in enumerate(lvz):
            m.block("metal_dark", w, 0, zj - z0 - BAND_DN, L,
                    BAND_UP + BAND_DN, 0.02, 0.07,
                    _shade(C_BAND, 0.94 + 0.012 * (j * 7 % 5)))
        m.block("metal_dark", w, 0, z1 - CROWN - z0, L, CROWN, 0.02, 0.07, C_BAND)
        for j in range(5):                  # louver lines in the crown
            m.block("metal_dark", w, 0, z1 - CROWN + 0.18 + j * 0.30 - z0,
                    L, 0.06, 0.07, 0.09, _shade(C_BAND, 0.78))
        # vision glass: calm per-floor tone drift (no per-bay patchwork)
        zones = [(lvz[j] + BAND_UP, lvz[j + 1] - BAND_DN) for j in range(lv - 2)]
        zones.append((lvz[-1] + BAND_UP, z1 - CROWN))
        for j, (va, vb) in enumerate(zones):
            if vb - va < 0.15:
                continue
            t = (j * 3 % 4) / 3.0
            m.panel("glass_curtain", w, 0.06, va - z0, L - 0.12, vb - va,
                    0.03, _shade(glass, 0.975 + 0.025 * t))
        for k in range(nv):                 # mullions over the glass
            s = k * bw
            if k:
                m.block("metal_dark", w, s - MULL_W / 2, zg - z0, MULL_W,
                        z1 - zg, 0.04, MULL_D, frame)
            m.block("metal_dark", w, s + bw - MULL_W / 2, zg - z0, MULL_W,
                    z1 - zg, 0.04, MULL_D, frame)
        # corner posts
        m.block("metal_dark", w, -MULL_W / 2, 0, MULL_W * 1.4, z1 - z0,
                0.0, MULL_D + 0.02, frame)
        m.block("metal_dark", w, L - MULL_W * 1.2, 0, MULL_W * 1.4, z1 - z0,
                0.0, MULL_D + 0.02, frame)
        # parapet + metal cap
        m.block("concrete", w, 0, z1 - z0, L, PH, 0.02, 0.24, _shade(C_CONC, 0.95))
        m.block("metal_dark", w, 0, z1 + PH - z0, L, 0.07, -0.06, 0.30, C_MET)

    # ---------------------------------------------------- roof (lod 0)
    if lod == 0:
        m.polygon("roof_bitumen", ring, z1, color=deck)
        _roof_plant(m, walls, ring, z1)

    # ---------------------------------------------------- entrance + sign
    _entrance(m, walls[ei], zg, z0, lod)
    _sign(m, walls[ei], text, tw, z1, z0, letter, lod)


def _entrance(m, w, zg, z0, lod):
    """Glass vestibule with canopy, landing and steps on the street edge."""
    c = w.L / 2
    s0, s1 = c - VW / 2, c + VW / 2
    gx, gy = w.at(c, VD + 1.2, 0)[:2]
    gz = float(ground(gx, gy))
    d = zg - gz
    if d > -0.1:
        m.block("concrete", w, s0 - 0.5, gz - 0.15 - z0, VW + 1.0,
                max(0.15, d + 0.15), 0, VD + 0.35, _shade(C_CONC, 0.88))
    if d > 0.12:                                  # steps down to the ground
        st = max(1, min(4, round(d / 0.17)))
        rise = d / st
        for k in range(st):
            m.block("concrete", w, c - 1.8, zg - (k + 1) * rise - z0, 3.6,
                    rise, VD + 0.35 + k * 0.32, VD + 0.35 + (k + 1) * 0.32,
                    _shade(C_CONC, 0.92 - 0.02 * k))
    if lod == 1:                                  # lite: glass + canopy only
        m.panel("glass", w, s0, zg - z0, VW, VH, 0.05, _shade(C_GLASS, 0.82))
        m.block("concrete", w, s0 - 0.6, zg + VH - z0, VW + 1.2, 0.32,
                0, VD + 0.35, _shade(C_CONC, 0.95))
        m.block("metal_dark", w, s0 - 0.6, zg + VH - z0, VW + 1.2, 0.32,
                VD + 0.35, VD + 0.40, _shade(C_FR, 0.9))
        return
    wl = Wall(w.at(s0, 0, 0)[:2], w.at(s0, VD, 0)[:2], zg, zg + VH)
    wr = Wall(w.at(s1, VD, 0)[:2], w.at(s1, 0, 0)[:2], zg, zg + VH)
    wf = Wall(w.at(s0, VD, 0)[:2], w.at(s1, VD, 0)[:2], zg, zg + VH)
    m.wall("glass", wl, color=C_DARK)
    m.wall("glass", wr, color=C_DARK)
    m.wall("glass", wf, color=_shade(C_GLASS, 0.82))
    for su in (VW / 2 - 1.2, VW / 2, VW / 2 + 1.2):       # door frames
        m.block("metal_dark", wf, su - 0.04, 0, 0.08, 2.75, 0, 0.09,
                _shade(C_FR, 0.85))
    m.block("metal_dark", wf, VW / 2 - 1.25, 2.65, 2.5, 0.10, 0, 0.09,
            _shade(C_FR, 0.85))
    m.block("metal_dark", wf, 0, 0, 0.08, VH, 0, 0.09, _shade(C_FR, 0.85))
    m.block("metal_dark", wf, VW - 0.08, 0, 0.08, VH, 0, 0.09, _shade(C_FR, 0.85))
    m.block("metal_dark", wf, 0, VH - 0.08, VW, 0.08, 0, 0.09, _shade(C_FR, 0.85))
    m.block("concrete", w, s0 - 0.6, zg + VH - z0, VW + 1.2, 0.32,
            0, VD + 0.35, _shade(C_CONC, 0.95))         # canopy
    m.block("metal_dark", w, s0 - 0.6, zg + VH - z0, VW + 1.2, 0.32,
            VD + 0.35, VD + 0.40, _shade(C_FR, 0.9))    # fascia edge
    for su in (s0 - 0.35, s1 + 0.35):                   # canopy posts
        m.tube("metal_dark",
               [w.at(su, zg - z0, VD + 0.22), w.at(su, zg + VH - z0, VD + 0.22)],
               0.06, 8, _shade(C_FR, 0.75))


def _sign(m, w, text, tw, z1, z0, letter, lod):
    """Name in white letters on a dark board under the crown band."""
    bw2 = tw + 1.6
    v0 = z1 - PH - 0.35 - SBH - z0
    m.block("flat", w, w.L / 2 - bw2 / 2, v0, bw2, SBH, 0.12, 0.40, C_BOARD)
    if lod == 0:
        block_text(m, w, w.L / 2 - tw / 2, v0 + 0.4, text, SH, letter,
                   n=0.42, depth=0.06)


def _roof_plant(m, walls, ring, z1):
    """Stair core, an enclosed plant penthouse (AHUs inside, louvers on the
    side), roof vents, and the mast standing on the penthouse - nothing may
    float on the open deck."""
    w = max(walls, key=lambda w: w.L)
    ang = math.degrees(math.atan2(w.d[1], w.d[0]))
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    # stair core near one end
    px, py = cx - w.d[0] * 14.0 - w.n[0] * 4.5, cy - w.d[1] * 14.0 - w.n[1] * 4.5
    ptx, pty = cx + w.d[0] * 5.5 - w.n[0] * 4.0, cy + w.d[1] * 5.5 - w.n[1] * 4.0
    m.box("concrete_panel", (px, py, z1 + 1.4), (4.6, 3.0, 2.8), ang, C_PLANT)
    # plant penthouse: one low box that encloses the AHUs, louvered sides
    PXL, PYW, PZH = 13.0, 5.6, 2.5
    m.box("roof_metal", (ptx, pty, z1 + PZH / 2), (PXL, PYW, PZH), ang, C_PLANT)
    m.box("metal_dark", (ptx, pty, z1 + PZH + 0.05), (PXL - 0.3, PYW - 0.3, 0.10),
          ang, _shade(C_MET, 1.1))
    for j in range(3):                                   # louver strips
        m.box("metal_dark", (ptx, pty, z1 + 0.55 + j * 0.62),
              (PXL + 0.06, PYW + 0.06, 0.16), ang, _shade(C_PLANT, 0.72))
    # vents standing on the penthouse roof (anchored, not floating)
    for dt in (-3.5, 0.5, 4.0):
        qx = ptx + math.cos(math.radians(ang)) * dt
        qy = pty + math.sin(math.radians(ang)) * dt
        m.tube("metal_dark", [(qx, qy, z1 + PZH), (qx, qy, z1 + PZH + 0.9)],
               0.22, 6, _shade(C_MET, 1.15))
        m.box("metal_dark", (qx, qy, z1 + PZH + 0.98), (0.7, 0.7, 0.14), ang,
              _shade(C_MET, 1.0))
    # mast on the penthouse centre, red light on top
    m.tube("metal_dark", [(ptx, pty, z1 + PZH), (ptx, pty, z1 + PZH + 6.4)],
           0.075, 8, C_MET)
    m.box("light_red", (ptx, pty, z1 + PZH + 6.54), (0.24, 0.24, 0.28), 0,
          (0.9, 0.16, 0.12))