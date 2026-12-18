# -*- coding: utf-8 -*-
"""Стадион Академик (Stadion Akademik), Sofia, Slatina / Vasil Levsovsko (w597064883).

A two-storey grandstand building (cadastre: 2 floors, 6.2 m over ground),
137.4 x 26.4 m, running NNW-SSE. The long WEST side (map edge 1, the
service-road side) is the back of house: painted concrete, a ribbon of
upper-floor windows, ground-floor bays with pilasters, the main entrance
with a canopy and the block-letter СТАДИОН АКАДЕМИК board, a glass
storefront for the Фитнес Академик gym near the south end and a massage
studio door beside the entrance. The long EAST side faces the pitch: a
covered stand with 17 terraced rows of faded-blue seats (many missing now)
with aisles, a dark ad wall at pitch level and a LOW CURVED CONCRETE
CANOPY on a row of set-back columns, lower than the flat roof of the
two-storey block. The end walls face the service road with emergency exits
and extraction louvres.

POIs on edge 1 (u from the north end): entrance 52.98, massage 49.93,
fitness 94.18 (= s 29.1 from the south end).
"""
import math
import numpy as np
from ks import Wall, Opening
from signs import sign_uv

# ---- colours (muted, sun-faded)
CONC = '#b6b0a4'        # facade concrete
CONC_D = '#9a948a'      # reveals / shadowed concrete
PANEL = '#c3bdb1'       # pilasters, sills, portal frame
TREADC = '#c9c5ba'      # stand treads, weathered
TREADW = ('#c9c5ba', '#c0bbad', '#b7b2a5', '#c5c1b3')   # tread shades row by row
STAINC = ('#8f897c', '#97917f', '#7f7a6d', '#8a8478')   # dirt on the treads
MOSSC = '#5f6b52'       # moss / damp in the lower rows
RISERC = '#8e8a80'      # stand risers (shadow)
SEAT = '#4e6a86'        # faded blue seats
SEAT2 = '#5a7590'
SEAT3 = '#476280'
SEAT4 = '#7c8894'       # worn / pale seat
ADWALL = '#4a4741'      # ad wall base
ADP1 = '#c0bbac'        # ad panels: pale
ADP2 = '#8a4f3d'        # ad panels: faded red
ADP3 = '#5c6b74'        # ad panels: grey-blue
MINT = '#9aa09a'
COLC = '#b8b2a6'        # columns
ROOFC = '#77756e'       # roof membrane
FASCIAC = '#45433e'     # roof fascia, canopy, gutter
DARK = '#2e2b26'        # interior shadow
DOORC = '#46525e'       # door leaves
GLASSC = '#5d6a70'      # window glass
BLUEB = '#1c3550'       # name board
LETTER = '#eceae2'      # name-board letters
PAVC = '#b0aaa0'        # entrance landing
PIPE = '#5c6064'        # downpipes

TB = 8.15               # block depth (back row of seats against it)
TF = 25.05              # front edge of the first row tread
NROW = 17
RISER = 0.2235
TREAD = 0.994
S0, S1 = 2.7, 133.3     # seating extent along the strip (fills the open east edge)
AISLES = [22.0, 47.0, 72.0, 97.0]
U_ENT, U_MAS, U_GYM = 52.98, 49.93, 94.18    # on edge 1, u from the north end

# ---------------------------------------------------------------- block letters
# (copied pattern from the Slavia stadium landmark; glyphs on a 7-unit height)
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 5, 1), (0, 3, 4, 4), (0, 6, 5, 7), (0, 0, 1, 7)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2, 7), (3, 2.5), (2, 2.5)],
          [(3, 7), (4, 7), (3, 2.5), (2, 2.5)]],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Closed solid prism of a CCW (u,v) polygon extruded n0..n1 out of the wall."""
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):                       # front (faces out)
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):                       # back (faces in)
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):                              # sides, oriented outward
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L                    # right of travel = outward for a CCW polygon
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    """Block Cyrillic letters as SOLID prisms standing out of a wall."""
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
    return len(text) * ADV * (h / 7.0)


def _q(m, mat, pts, color, aim):
    """Quad through 4 3D points, wound so its normal faces `aim`."""
    p = [np.asarray(q, float) for q in pts]
    n = np.cross(p[1] - p[0], p[3] - p[0])
    if float(np.dot(n, np.asarray(aim, float) - p[0])) < 0:
        p = p[::-1]
    m.quad(mat, p[0], p[1], p[2], p[3], color)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    ZT = z1 - 0.5                     # underside of the roof slab (deep edge beam)
    VG = zg - z0                      # ground floor in wall-v
    H = ZT - z0                       # wall height
    front_z = zg - 0.68               # first row floor (-16.35)
    back_z = front_z + (NROW - 1) * RISER

    P2 = np.asarray(ring[2], float)
    shat = np.asarray(ring[1], float) - P2
    shat = shat / np.linalg.norm(shat)          # along the strip, south -> north
    that = np.array([shat[1], -shat[0]])           # east, towards the pitch

    def F(s, t, z=None):
        p = P2 + shat * s + that * t
        return (float(p[0]), float(p[1])) if z is None else (float(p[0]), float(p[1]), float(z))

    wallc = P.get("wall_color") or CONC
    roofc = P.get("roof_color") or ROOFC

    # canopy geometry: a low curved slab over the stand, lower than the block roof
    CA_T0, CA_T1 = TB + 0.2, 26.6          # from the block face out to the pitch

    def caz(f):                            # canopy top: gentle drop toward the pitch
        return ZT - 1.0 * (f ** 1.3)

    # ------------------------------------------------------------ far away: massing
    if lod == 2:
        m.prism("flat", ring, z0, z1, color=wallc)
        return

    # ------------------------------------------------------------ the shell walls
    for i in (0, 3, 5):                         # chamfer corners (edge 4 stays open)
        m.wall("concrete", Wall(ring[i], ring[(i + 1) % len(ring)], z0, ZT), color=wallc)
    # the two end walls face the service road: plain concrete, but with an
    # emergency exit, two extraction louvres, downpipes and base grime
    ends = []
    for ra, rb in ((ring[2], ring[3]), (ring[6], ring[0])):
        wEnd = Wall(ra, rb, z0, ZT)
        L = wEnd.L
        ops = [Opening(L / 2 - 0.65, VG, 1.3, 2.2, .22),
               Opening(L * 0.24 - 0.55, VG + 3.45, 1.1, 0.7, .18),
               Opening(L * 0.76 - 0.55, VG + 3.45, 1.1, 0.7, .18)]
        m.wall("concrete", wEnd, ops, color=wallc, reveal_color=CONC_D)
        ends.append(wEnd)
    # the block's east wall (back of the stand), u = s - 0.5
    wE = Wall(F(0.6, TB), F(S1 + 0.2, TB), z0, ZT)
    m.wall("concrete", wE, color=CONC_D)
    # north end wall closing the bowl at the chamfer
    m.wall("concrete", Wall(F(S1 + 0.2, TB), F(S1 + 0.2, TF), z0, ZT), color=CONC_D)

    # ------------------------------------------------------------ west facade (edge 1)
    w1 = Wall(ring[1], ring[2], z0, ZT)          # u from the NORTH end, L = 123.3
    L1 = w1.L

    # ground-floor bays: windows and a few service doors
    openings = [Opening(U_ENT - 2.0, VG, 4.0, 2.75, .35)]
    wins, doors = [], []
    u = 3.0
    while u < L1 - 2.0:
        c = u + 0.85
        if not (48.5 < c < 56.8) and not (90.0 < c < 98.5):
            if r.random() < 0.2:
                openings.append(Opening(u + 0.25, VG, 1.2, 2.3, .16))
                doors.append(u + 0.25)
            else:
                openings.append(Opening(u, VG + 0.95, 1.7, 1.65, .14))
                wins.append(u)
        u += 4.12
    # the gym storefront opening
    openings.append(Opening(U_GYM - 2.8, VG, 5.6, 2.72, .15))
    # the upper-floor ribbon window band (a real hole, the glass sits recessed in it)
    openings.append(Opening(6.0, VG + 3.45, L1 - 12.0, 1.3, .3))
    m.wall("concrete", w1, openings, color=wallc, reveal_color=CONC_D)

    if lod == 1:
        # ---- simple facade: glass panels, entrance, boards
        for u in wins:
            m.panel("glass", w1, u, VG + 0.95, 1.7, 1.65, -.12, GLASSC)
        for u in doors:
            m.panel("door", w1, u, VG, 1.2, 2.3, -.14, DOORC)
        m.panel("flat", w1, U_ENT - 2.0, VG, 4.0, 2.75, -.33, DARK)
        m.panel("door", w1, U_ENT - 1.3, VG, 1.25, 2.4, -.18, DOORC)
        m.panel("door", w1, U_ENT + 0.05, VG, 1.25, 2.4, -.18, DOORC)
        m.panel("glass", w1, U_ENT - 1.3, VG + 2.4, 2.6, 0.35, -.18, GLASSC)
        m.block("concrete", w1, U_ENT - 2.6, VG - 0.18, 5.2, 0.2, 0, 1.0, PAVC)   # landing
        m.block("metal_dark", w1, U_ENT - 2.8, VG + 3.0, 5.6, 0.16, 0, 1.3, FASCIAC)  # canopy
        m.block("flat", w1, U_ENT - 4.7, VG + 4.95, 9.4, 0.9, 0, 0.14, BLUEB)      # name board
        m.panel("glass", w1, U_GYM - 2.65, VG + 0.05, 5.3, 2.6, -.12, GLASSC)
        m.block("metal_dark", w1, U_GYM - 1.7, VG + 2.85, 3.4, 0.85, 0, 0.22, "#26262a")
        m.quad("sign", w1.at(U_GYM - 1.5, VG + 2.95, .24), w1.at(U_GYM + 1.5, VG + 2.95, .24),
               w1.at(U_GYM + 1.5, VG + 3.63, .24), w1.at(U_GYM - 1.5, VG + 3.63, .24),
               uv=sign_uv("ФИТНЕС"))
        m.panel("door", w1, U_MAS - 0.6, VG, 1.2, 2.15, -.14, DOORC)
    else:
        # ---- full facade: sills, pilasters, ribbon, mullions, letters, pipes
        for u in wins:
            m.block("concrete", w1, u - 0.15, VG + 0.81, 2.0, 0.16, 0, 0.07, PANEL)   # sill
            m.block("concrete", w1, u - 0.12, VG + 2.6, 1.94, 0.12, 0, 0.05, PANEL)   # head
        for u in doors:
            m.panel("door", w1, u, VG, 1.2, 2.3, -.14, DOORC)
            m.block("concrete", w1, u - 0.12, VG + 2.3, 1.44, 0.12, 0, 0.06, PANEL)
        # pilasters between the bays
        pu = 0.9
        while pu < L1 - 1.0:
            if not (47.8 < pu < 57.4) and not (89.8 < pu < 98.8):
                m.block("concrete", w1, pu, VG - 0.15, 0.5, 3.42, 0, 0.1, PANEL)
            pu += 4.12
        # string course under the ribbon
        m.block("concrete", w1, 1.0, VG + 3.08, L1 - 2.0, 0.18, 0, 0.09, PANEL)
        # the ribbon: recessed glass band with mullions in the hole
        m.panel("glass", w1, 6.0, VG + 3.45, L1 - 12.0, 1.3, -.18, GLASSC)
        nu = int((L1 - 12.0) / 1.55)
        for k in range(1, nu):
            uu = 6.0 + k * (L1 - 12.0) / nu
            m.quad("metal_dark", w1.at(uu - 0.035, VG + 3.45, -0.06), w1.at(uu + 0.035, VG + 3.45, -0.06),
                   w1.at(uu + 0.035, VG + 4.75, -0.06), w1.at(uu - 0.035, VG + 4.75, -0.06), DARK)
        m.block("concrete", w1, 6.0, VG + 3.3, L1 - 12.0, 0.16, 0, 0.08, PANEL)       # ribbon sill
        m.block("concrete", w1, 6.0, VG + 4.74, L1 - 12.0, 0.16, 0, 0.08, PANEL)      # ribbon head
        # entrance: dark interior, door leaves, portal frame, canopy, landing
        m.panel("flat", w1, U_ENT - 2.0, VG, 4.0, 2.75, -.34, DARK)
        m.panel("door", w1, U_ENT - 1.35, VG, 1.3, 2.4, -.2, DOORC)
        m.panel("door", w1, U_ENT + 0.05, VG, 1.3, 2.4, -.2, DOORC)
        m.panel("glass", w1, U_ENT - 1.35, VG + 2.4, 2.7, 0.35, -.2, GLASSC)
        m.block("concrete", w1, U_ENT - 2.38, VG, 0.38, 2.75, 0, 0.16, PANEL)
        m.block("concrete", w1, U_ENT + 2.0, VG, 0.38, 2.75, 0, 0.16, PANEL)
        m.block("concrete", w1, U_ENT - 2.38, VG + 2.75, 4.76, 0.23, 0, 0.16, PANEL)
        m.block("metal_dark", w1, U_ENT - 2.8, VG + 3.0, 5.6, 0.16, 0, 1.3, FASCIAC)
        m.block("concrete", w1, U_ENT - 2.6, VG - 0.18, 5.2, 0.2, 0, 1.0, PAVC)
        # name board + block letters
        m.block("flat", w1, U_ENT - 4.7, VG + 4.95, 9.4, 0.9, 0, 0.14, BLUEB)
        txt = "СТАДИОН АКАДЕМИК"
        tw = text_width(txt, 0.62)
        block_text(m, w1, U_ENT - tw / 2, VG + 5.12, txt, 0.62, LETTER, .16, depth=.05)
        # gym storefront: mullions + fascia sign
        for k in (1, 2, 3):
            uu = U_GYM - 2.8 + k * 1.4
            m.block("metal_dark", w1, uu - 0.04, VG, 0.08, 2.72, -.12, 0.0, DARK)
        m.block("metal_dark", w1, U_GYM - 2.8, VG + 2.62, 5.6, 0.1, -.12, 0.02, DARK)
        m.block("metal_dark", w1, U_GYM - 1.7, VG + 2.85, 3.4, 0.85, 0, 0.22, "#26262a")
        m.quad("sign", w1.at(U_GYM - 1.5, VG + 2.95, .24), w1.at(U_GYM + 1.5, VG + 2.95, .24),
               w1.at(U_GYM + 1.5, VG + 3.63, .24), w1.at(U_GYM - 1.5, VG + 3.63, .24),
               uv=sign_uv("ФИТНЕС"))
        # massage door head
        m.block("concrete", w1, U_MAS - 0.72, VG + 2.15, 1.44, 0.14, 0, 0.09, PANEL)
        # downpipes (in front of the facade, between the bays)
        for du in (10.5, 44.0, 84.5, 117.0):
            m.tube("metal", [w1.at(du, H - 0.1, 0.18), w1.at(du, VG - 0.3, 0.18)], .055, 6, PIPE)

    # ------------------------------------------------------------ end-wall fittings
    for wEnd in ends:
        L = wEnd.L
        # emergency exit: dark leaf recessed in the cut, head, landing step
        m.panel("door", wEnd, L / 2 - 0.55, VG, 1.1, 2.1, -.16, DOORC)
        m.block("concrete", wEnd, L / 2 - 0.8, VG + 2.2, 1.6, 0.14, 0, 0.07, PANEL)
        m.block("concrete", wEnd, L / 2 - 0.95, VG - 0.16, 1.9, 0.18, 0, 0.75, PAVC)
        # louver slats across the two vent openings
        for lu in (L * 0.24, L * 0.76):
            for sl in range(3):
                m.block("metal_dark", wEnd, lu - 0.55, VG + 3.5 + sl * 0.22, 1.1, 0.08, -.02, 0.06, PIPE)
        # downpipes at both corners of the wall
        for du in (1.4, L - 1.4):
            m.tube("metal", [wEnd.at(du, H - 0.3, 0.17), wEnd.at(du, VG - 1.3, 0.17)], .05, 6, PIPE)
        if lod == 0:
            # grime / damp patches just above ground level
            for k in range(5):
                gu = 0.8 + r.random() * (L - 3.0)
                gw = 1.0 + r.random() * 1.8
                gh = 0.6 + r.random() * 1.0
                _q(m, "flat", [wEnd.at(gu, VG - 0.25, .02), wEnd.at(gu + gw, VG - 0.25, .02),
                               wEnd.at(gu + gw, VG - 0.25 + gh, .02), wEnd.at(gu, VG - 0.25 + gh, .02)],
                   ("#9a948a", "#8f897c", "#a29b8d")[k % 3], wEnd.at(gu, VG, 1.0))

    # ------------------------------------------------------------ the stand
    # ad wall at pitch level (kept inside the chamfered corners)
    ad_ring = [F(2.3, 25.45), F(S1 + 0.8, 25.45), F(S1 + 0.8, 25.75), F(2.3, 25.75)]
    m.prism("concrete", [tuple(p) for p in ad_ring], front_z - 0.6, front_z + 0.63, color=ADWALL)
    if lod == 0:
        # ad panels on the pitch-facing side
        k = 0
        s = 2.6
        while s + 4.5 < S1 + 0.5:
            col = (ADP1, ADP2, ADP3, MINT)[k % 4]
            _q(m, "flat", [F(s, 25.77, front_z - 0.43), F(s + 4.5, 25.77, front_z - 0.43),
                           F(s + 4.5, 25.77, front_z + 0.5), F(s, 25.77, front_z + 0.5)],
               col, F(s + 2.25, 30.0, front_z))
            s += 4.85
            k += 1

    # terraced rows
    for i in range(NROW):
        t1 = TF - i * TREAD
        t0 = t1 - TREAD
        z = front_z + i * RISER
        _q(m, "concrete", [F(S0, t0, z), F(S1, t0, z), F(S1, t1, z), F(S0, t1, z)],
           TREADW[i % 4], F((S0 + S1) / 2, (t0 + t1) / 2, z + 1.0))
        if i:
            _q(m, "concrete", [F(S0, t1, z - RISER), F(S1, t1, z - RISER), F(S1, t1, z), F(S0, t1, z)],
               RISERC, F((S0 + S1) / 2, t1 + 1.0, z))
    # front step wall down to the pitch
    _q(m, "concrete", [F(S0, TF, front_z - 0.55), F(S1, TF, front_z - 0.55),
                       F(S1, TF, front_z), F(S0, TF, front_z)],
       RISERC, F((S0 + S1) / 2, TF + 1.0, front_z))

    if lod == 0:
        # seats: modules of 3 quads (back, pan, front skirt), aisles skipped
        sm = 0.94
        ns = int((S1 - S0 - 0.1) / sm)
        for i in range(NROW):
            t1 = TF - i * TREAD
            t0 = t1 - TREAD
            z = front_z + i * RISER + 0.02
            for j in range(ns):
                s0 = S0 + 0.05 + j * sm
                s1 = s0 + sm
                mid = (s0 + s1) / 2
                if any(abs(mid - a) < 1.05 for a in AISLES):
                    continue
                if r.random() < 0.16:          # missing / stolen seats, as in photo 094
                    continue
                p = r.random()
                col = SEAT if p < 0.55 else (SEAT2 if p < 0.8 else (SEAT3 if p < 0.95 else SEAT4))
                a, b_ = s0 + 0.03, s1 - 0.03
                # back
                _q(m, "flat", [F(a, t0 + 0.12, z + 0.38), F(b_, t0 + 0.12, z + 0.38),
                               F(b_, t0 + 0.12, z + 0.8), F(a, t0 + 0.12, z + 0.8)],
                   col, F(mid, t0 + 1.5, z + 0.6))
                # pan
                _q(m, "flat", [F(a, t0 + 0.12, z + 0.38), F(b_, t0 + 0.12, z + 0.38),
                               F(b_, t0 + 0.52, z + 0.38), F(a, t0 + 0.52, z + 0.38)],
                   col, F(mid, t0 + 0.32, z + 1.4))
                # front skirt
                _q(m, "flat", [F(a, t0 + 0.52, z), F(b_, t0 + 0.52, z),
                               F(b_, t0 + 0.52, z + 0.38), F(a, t0 + 0.52, z + 0.38)],
                   col, F(mid, t0 + 1.5, z + 0.2))
        # stepped side walls closing the bowl ends (0.18 m thick)
        for i in range(NROW):
            t1 = TF - i * TREAD
            t0 = t1 - TREAD
            z = front_z + i * RISER + 0.85
            for s, sgn in ((S0 - 0.18, -1.0), (S1 + 0.18, 1.0)):
                si = s - sgn * 0.18                     # bowl-side face
                _q(m, "concrete", [F(s, t0, z0 + 0.5), F(s, t1, z0 + 0.5), F(s, t1, z), F(s, t0, z)],
                   CONC, F(s + sgn * 2.0, (t0 + t1) / 2, z - 0.5))
                _q(m, "concrete", [F(si, t0, z0 + 0.5), F(si, t1, z0 + 0.5), F(si, t1, z), F(si, t0, z)],
                   CONC_D, F(si - sgn * 2.0, (t0 + t1) / 2, z - 0.5))
                _q(m, "concrete", [F(s, t0, z), F(si, t0, z), F(si, t1, z), F(s, t1, z)],
                   TREADC, F((s + si) / 2, (t0 + t1) / 2, z + 1.0))
        # weathering: dirt stains on tread tops, moss / damp in the lower rows
        for k in range(46):
            i = r.randrange(NROW)
            t1 = TF - i * TREAD
            t0 = t1 - TREAD
            z = front_z + i * RISER + 0.025
            su = S0 + r.random() * (S1 - S0 - 4.0)
            wdt = 1.5 + r.random() * 3.0
            _q(m, "flat", [F(su, t0 + 0.1, z), F(su + wdt, t0 + 0.1, z),
                           F(su + wdt, t1 - 0.08, z), F(su, t1 - 0.08, z)],
               STAINC[k % 4], F(su, (t0 + t1) / 2, z + 1.0))
        for k in range(26):
            i = r.randrange(9)
            t1 = TF - i * TREAD
            z = front_z + i * RISER
            su = S0 + r.random() * (S1 - S0 - 3.0)
            wdt = 1.0 + r.random() * 2.5
            _q(m, "flat", [F(su, t1 + 0.02, z - RISER + 0.05), F(su + wdt, t1 + 0.02, z - RISER + 0.05),
                           F(su + wdt, t1 + 0.02, z - 0.07), F(su, t1 + 0.02, z - 0.07)],
               MOSSC, F(su, t1 + 1.0, z))
        # vomitory doors in the block wall at the aisles
        for a in AISLES:
            uu = a - 0.5
            m.panel("flat", wE, uu - 0.8, back_z - z0, 1.6, 2.05, 0.03, DARK)
        # columns set back under the canopy, with knee braces to its underside
        bot = -17.3
        fc = (25.9 - CA_T0) / (CA_T1 - CA_T0)
        ztop = caz(fc) - 0.15
        for k in range(25):
            s = 3.0 + k * (128.0 / 24)
            x, y = F(s, 25.9)
            hgt = ztop - bot
            m.box("concrete", (x, y, bot + hgt / 2), (0.42, 0.42, hgt), 0, COLC)
            _q(m, "concrete", [F(s - 0.1, 25.9, ztop), F(s - 0.1, 26.45, caz(1.0) - 0.2),
                               F(s - 0.1, 26.45, caz(1.0) - 0.34), F(s - 0.1, 25.9, ztop - 0.14)],
               CONC_D, F(s + 1.0, 26.2, ztop))
        # light strips on the canopy soffit
        fl = (17.0 - CA_T0) / (CA_T1 - CA_T0)
        zl = caz(fl) - 0.16
        for k in range(14):
            s = 6.0 + k * 9.5
            _q(m, "flat", [F(s - 0.4, 16.8, zl), F(s + 0.4, 16.8, zl),
                           F(s + 0.4, 17.2, zl), F(s - 0.4, 17.2, zl)],
               "#d8d6c8", F(s, 17.0, zl - 1.0))
    else:
        # lod1: seat bands as single quads, no clutter
        for i in range(NROW):
            t1 = TF - i * TREAD
            t0 = t1 - TREAD
            z = front_z + i * RISER + 0.3
            _q(m, "flat", [F(S0, t0, z), F(S1, t0, z), F(S1, t1, z), F(S0, t1, z)],
               SEAT, F((S0 + S1) / 2, (t0 + t1) / 2, z + 1.0))
        for s, sgn in ((S0 - 0.18, -1.0), (S1 + 0.18, 1.0)):
            t0, t1 = TF - NROW * TREAD, TF
            z = back_z + 0.85
            _q(m, "concrete", [F(s, t0, z0 + 0.5), F(s, t1, z0 + 0.5), F(s, t1, z), F(s, t0, z)],
               CONC, F(s + sgn * 2.0, (t0 + t1) / 2, z - 0.5))
        bot = -17.3
        fc = (25.9 - CA_T0) / (CA_T1 - CA_T0)
        for k in range(25):
            s = 3.0 + k * (128.0 / 24)
            x, y = F(s, 25.9)
            hgt = caz(fc) - 0.15 - bot
            m.box("concrete", (x, y, bot + hgt / 2), (0.42, 0.42, hgt), 0, COLC)

    # ------------------------------------------------------------ roofs: block slab + low stand canopy
    # (the real stand has a lower curved canopy over the terrace and the two-
    # storey block keeps a flat roof - photos/wikimedia 018, 094)
    roof_ring = [F(-0.6, -0.5), F(138.2, -0.5), F(138.2, TB + 0.2), F(-0.6, TB + 0.2)]
    m.prism("roof_bitumen", [tuple(p) for p in roof_ring], ZT, z1, color=FASCIAC, top_color=roofc)
    th_st = math.degrees(math.atan2(shat[1], shat[0]))
    if lod == 0:
        # membrane seams + weathering patches + rooflights on the block roof
        s = 0.0
        while s < 137.0:
            _q(m, "flat", [F(s, -0.4, z1 + .012), F(s + .07, -0.4, z1 + .012),
                           F(s + .07, TB + .1, z1 + .012), F(s, TB + .1, z1 + .012)],
               "#6a675f", F(s, 13.0, z1 + 1.0))
            s += 4.0
        for k in range(10):
            su = r.random() * 130.0
            tv = r.random() * 7.0
            pw, ph = 2.5 + r.random() * 3.0, 1.0 + r.random() * 1.5
            _q(m, "flat", [F(su, tv, z1 + .014), F(su + pw, tv, z1 + .014),
                           F(su + pw, tv + ph, z1 + .014), F(su, tv + ph, z1 + .014)],
               ("#7b786e", "#6f6c63", "#84817a")[k % 3], F(su, tv, z1 + 1.0))
        for su in (30.0, 88.0):
            m.box("glass", F(su, 4.0, z1 + .09), (3.2, 1.6, .18), th_st, GLASSC)
        m.box("metal_dark", F(120.0, 5.5, z1 + .25), (1.2, 1.2, .5), th_st, "#8a877e")
    # the canopy sheet: top + soffit as curved quad strips
    NSEG = 10
    for i in range(NSEG):
        fa, fb = i / NSEG, (i + 1) / NSEG
        ta, tb = CA_T0 + (CA_T1 - CA_T0) * fa, CA_T0 + (CA_T1 - CA_T0) * fb
        za, zb = caz(fa), caz(fb)
        _q(m, "roof_bitumen", [F(-0.6, ta, za), F(138.2, ta, za), F(138.2, tb, zb), F(-0.6, tb, zb)],
           roofc, F(69.0, (ta + tb) / 2, za + 1.0))
        _q(m, "flat", [F(-0.6, ta, za - .15), F(138.2, ta, za - .15),
                       F(138.2, tb, zb - .15), F(-0.6, tb, zb - .15)],
           "#3d3a34", F(69.0, (ta + tb) / 2, za - 2.0))
        for se, sg in ((-0.6, -1.0), (138.2, 1.0)):
            _q(m, "metal_dark", [F(se, ta, za), F(se, tb, zb), F(se, tb, zb - .15), F(se, ta, za - .15)],
               FASCIAC, F(se + sg * 2.0, (ta + tb) / 2, za))
    # deep dark fascia band along the pitch-side edge
    _q(m, "metal_dark", [F(-0.6, CA_T1, caz(1.0) - .42), F(138.2, CA_T1, caz(1.0) - .42),
                         F(138.2, CA_T1, caz(1.0)), F(-0.6, CA_T1, caz(1.0))],
       FASCIAC, F(69.0, CA_T1 + 1.0, caz(1.0)))
    if lod == 0:
        # weathering streaks on the canopy top
        for k in range(8):
            su = r.random() * 130.0
            ff = 0.15 + r.random() * 0.7
            tc = CA_T0 + (CA_T1 - CA_T0) * ff
            _q(m, "flat", [F(su, tc, caz(ff) + .014), F(su + 2.0 + r.random() * 4.0, tc, caz(ff) + .014),
                           F(su + 2.0 + r.random() * 4.0, tc + 1.2, caz(ff + .07) + .014),
                           F(su, tc + 1.2, caz(ff + .07) + .014)],
               ("#7b786e", "#6f6c63")[k % 2], F(su, tc, caz(ff) + 1.0))