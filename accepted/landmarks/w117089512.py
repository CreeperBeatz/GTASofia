"""Православен храм "Рождество Богородично" - a small brick church with cream
concrete trim, modelled from its real footprint (west part set back between
v 2.03..14.66, full-width east part with a half-dome apse R 2.54 and two
rounded corner pilasters R 0.87) and the district church style
(photos/wikimedia/088.jpg):
  - red brick walls to eaves +8.0 m, gable roof (dark green-grey metal) with a
    cream concrete west gable carrying the icon niche;
  - west front: big arched niche with a tall dark window over an arched wooden
    door, two flanking arched windows on cream pilaster strips, diagonal struts;
  - bell tower on the west gable: cream prism, open belfry with arched
    openings, cornices, drum, dark dome and a cross;
  - north/south walls: arched windows with cream surrounds; apse: half-dome;
    concrete staircase entrance on the south wall (OSM kind=staircase).
Params: wall_color (brick), trim_color, roof_color."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall

BRICK = "#9c5a47"        # sun-faded red brick
CREAM = "#d6cfbc"        # cream concrete trim
CREAM2 = "#c4bca8"       # shaded cream
GLASS_D = "#2c363e"      # dark church glass
WOOD = "#6b4a2f"
ROOF = "#465248"         # dark green-grey metal roof
DOME = "#3f4a44"

# ---- named sizes (m above b.z0 unless stated) ----
V_N, V_S = 0.0, 16.85          # north / south wall lines (local v, +v = south)
U_E = 26.61                    # east wall line (apses spring from here)
U_WN, U_WS = 5.29, 5.31        # west setback step (notch corners)
V_W0, V_W1 = 2.03, 14.66       # west facade (u ~ 0) between the notches
VC = 8.43                      # roof ridge line / tower centre v
TW_X = 1.35                    # tower centre u
ZE = 8.0                       # brick eaves above ground
RIDGE = 10.9                   # roof ridge above ground
APSE_R, APSE_C = 2.54, 8.12    # apse half-dome radius / centre v
TW_W = 3.4                     # tower prism width
T_TOW = 9.7                    # tower prism base above ground (above the icon niche)
T_BEL = 11.3                   # belfry tier base above ground
T_COR = 12.6                   # first cornice top
T_DRUM = 12.85                 # drum tier base
T_DRUM_T = 13.75               # drum top / second cornice
DOME_T = 14.55                 # tower dome top


def _frame(b):
    """Local frame from the minimum rotated rectangle: u east-ish along the long
    axis, w south-ish across it, origin at the west corner of the MRR.
    Returns (origin, u, w, local ring of the real footprint)."""
    poly = Polygon(b.ring)
    pts = list(poly.minimum_rotated_rectangle.exterior.coords)[:-1]
    ds = [np.asarray(pts[(i + 1) % 4]) - np.asarray(pts[i]) for i in range(4)]
    i = int(np.argmax([np.hypot(*d) for d in ds]))
    u = ds[i] / np.hypot(*ds[i])
    w = np.array([u[1], -u[0]])                     # u turned -90 deg
    O = np.asarray(pts[i])
    cen = np.asarray(poly.centroid.coords[0])
    if np.dot(cen - O, w) < 0:
        w = -w
        O = np.asarray(pts[(i + 1) % 4])
    loc = (np.asarray(b.ring, float) - O) @ np.column_stack([u, w]).T
    return O, u, w, loc


def build(b, m, lod, r, P):
    O, u, w, loc = _frame(b)
    zg, z0 = b.zg, b.z0
    ze, ridge = zg + ZE, zg + RIDGE
    col_b = P.get("wall_color") or BRICK
    col_t = P.get("trim_color") or CREAM
    col_r = P.get("roof_color") or ROOF
    F = lambda a, c, z: tuple(np.append(O + u * a + w * c, z))     # local -> world 3D
    L2 = lambda a, c: tuple(O + u * a + w * c)                     # local -> world 2D

    # the real footprint in world coordinates (35 points, arcs included)
    ring = [tuple(p) for p in (O + u * loc[:, 0][:, None] + w * loc[:, 1][:, None])]
    ring = [(p[0], p[1]) for p in ring]
    if lod == 2:
        m.prism("flat", ring, z0, ze, color=col_b, top=True)
        m.quad("flat", F(-.35, -.35, ze - .05), F(U_E, -.35, ze - .05), F(U_E, VC, ridge),
               F(-.35, VC, ridge), color=col_r)
        m.quad("flat", F(-.35, V_S + .35, ze - .05), F(U_E, V_S + .35, ze - .05),
               F(U_E, VC, ridge), F(-.35, VC, ridge), color=col_r)
        m.prism("flat", [F(TW_X - TW_W / 2, VC - TW_W / 2, 0)[:2], F(TW_X + TW_W / 2, VC - TW_W / 2, 0)[:2],
                         F(TW_X + TW_W / 2, VC + TW_W / 2, 0)[:2], F(TW_X - TW_W / 2, VC + TW_W / 2, 0)[:2]],
                ze - 1.5, zg + T_COR, color=col_t, top=True)
        return

    # ---- brick body: the whole footprint ring up to the eaves
    m.prism("brick", ring, z0, ze, color=col_b, top=False)
    m.polygon("roof_bitumen", ring, ze, color="#6b675f")     # deck under the roof
    # plinth: a darker band around the bottom of every wall (2 cm out, no z-fight)
    pl = Polygon(ring).buffer(0.02).exterior
    m.prism("clinker", list(pl.coords)[:-1], z0, zg + 0.9, color="#7c4636", walls=True, top=False)

    # ---- gable roof: two slopes + ridge cap (west edge just behind the gable)
    m.quad("roof_metal", F(-0.06, V_N - 0.35, ze - 0.05), F(U_E, V_N - 0.35, ze - 0.05),
           F(U_E, VC, ridge), F(-0.06, VC, ridge), color=col_r)
    m.quad("roof_metal", F(-0.06, V_S + 0.35, ze - 0.05), F(-0.06, VC, ridge),
           F(U_E, VC, ridge), F(U_E, V_S + 0.35, ze - 0.05), color=col_r)
    m.quad("roof_metal", F(-0.06, VC - 0.16, ridge + 0.10), F(U_E, VC - 0.16, ridge + 0.10),
           F(U_E, VC + 0.16, ridge + 0.10), F(-0.06, VC + 0.16, ridge + 0.10), color="#39423c")
    # slope ends over the apse chord (brick gable pieces, facing east)
    for s, v0 in ((1, V_N), (-1, V_S)):
        pts = [F(U_E, v0, ze - 0.05), F(U_E, VC, ze - 0.05), F(U_E, VC, ridge)]
        m.tri("brick", pts if s > 0 else pts[::-1], color=col_b)

    # ---- west gable (cream) + icon niche
    m.tri("plaster", [F(-0.02, V_W1, ze), F(-0.02, V_W0, ze), F(-0.02, VC, ridge)], color=col_t)
    wG = Wall(F(-0.02, V_W0, 0)[:2], F(-0.02, V_W1, 0)[:2], ze, ridge + 0.2)
    cG = wG.L / 2
    arch_ring(m, wG, cG - 0.5, 0.30, 1.0, 1.5, 0.14, 0, 0.14, col_t)
    arch_glass(m, wG, cG - 0.42, 0.38, 0.84, 1.3, 0.05, "#4a3a28")

    # ---- west facade: niche, door, flanking windows (u runs north->south)
    wW = Wall(F(0, V_W0, 0)[:2], F(0, V_W1, 0)[:2], z0, ze)
    cW = wW.L / 2
    # big arched niche: brick band, cream band, cream panel, dark window
    arch_ring(m, wW, cW - 2.7, 3.30, 5.4, 4.5, 0.40, 0, 0.12, col_b, mat="brick")
    arch_ring(m, wW, cW - 2.2, 3.45, 4.4, 4.3, 0.45, 0, 0.20, col_t)
    arch_glass(m, wW, cW - 1.8, 3.60, 3.6, 3.9, 0.06, col_t, mat="plaster")
    arch_ring(m, wW, cW - 1.1, 3.75, 2.2, 3.6, 0.12, 0, 0.16, col_t)
    arch_glass(m, wW, cW - 1.1, 3.75, 2.2, 3.6, 0.08, GLASS_D)
    if lod == 0:
        for k in range(1, 5):                          # window grille bars
            m.panel("metal_dark", wW, cW - 1.1 + k * 0.44, 3.85, 0.05, 3.3, 0.10, "#20262b")
        m.panel("metal_dark", wW, cW - 1.1, 5.3, 2.2, 0.05, 0.10, "#20262b")
    # arched wooden door under the niche
    arch_ring(m, wW, cW - 1.25, 1.02, 2.5, 3.0, 0.30, 0, 0.16, col_t)
    arch_glass(m, wW, cW - 1.0, 1.02, 2.0, 2.75, 0.06, WOOD)
    m.block("wood", wW, cW - 0.03, 1.02, 0.06, 2.5, 0.07, 0.10, "#4a3a28")
    if lod == 0:
        m.block("concrete", wW, cW - 1.5, zg - z0 - 0.02, 3.0, 0.16, 0, 0.5, CREAM2)  # threshold
    # flanking arched windows on cream pilaster strips
    for uc in (2.05, wW.L - 2.05):
        m.block("plaster", wW, uc - 0.75, zg - z0, 1.5, ze - zg - 0.5, 0, 0.10, col_t)
        arch_glass(m, wW, uc - 0.5, 2.30, 1.0, 4.0, 0.12, GLASS_D)
        if lod == 0:
            m.panel("metal_dark", wW, uc - 0.02, 2.4, 0.04, 3.8, 0.13, "#20262b")
            m.panel("metal_dark", wW, uc - 0.5, 4.2, 1.0, 0.04, 0.13, "#20262b")

    # ---- north / south walls: tall arched windows with cream surrounds,
    #      corner pilasters and an eaves cornice band
    for p0, p1 in ((F(U_E - 0.01, V_N, 0)[:2], F(U_WN, V_N, 0)[:2]),
                   (F(U_WS, V_S, 0)[:2], F(U_E, V_S, 0)[:2])):
        wall = Wall(p0, p1, z0, ze)
        if wall.L < 1.2:
            continue
        for ue in (0.15, wall.L - 0.75):
            m.block("plaster", wall, ue, zg - z0, 0.6, ze - zg - 0.45, 0, 0.10, col_t)
        m.block("plaster", wall, 0.3, ze - z0 - 0.45, wall.L - 0.6, 0.45, 0, 0.12, CREAM2)
        n = max(1, round((wall.L - 2.0) / 3.2))
        for k in range(n):
            uc = 1.4 + (k + 0.5) * (wall.L - 2.8) / n
            arch_ring(m, wall, uc - 0.62, 1.70, 1.24, 4.0, 0.16, 0, 0.15, col_t)
            m.block("plaster", wall, uc - 0.74, 1.56, 1.48, 0.14, 0, 0.26, CREAM2)   # projecting sill
            arch_glass(m, wall, uc - 0.5, 1.80, 1.0, 3.8, 0.05, GLASS_D)
            if lod == 0:
                m.panel("metal_dark", wall, uc - 0.02, 1.9, 0.04, 3.6, 0.06, "#20262b")
                m.panel("metal_dark", wall, uc - 0.5, 3.15, 1.0, 0.05, 0.06, "#20262b")   # transom bar

    # ---- apse half-dome
    ax, ay = F(U_E, APSE_C, 0)[:2]
    m.revolve("roof_metal", [(APSE_R, ze - 0.05), (APSE_R * 0.97, ze + 0.55), (APSE_R * 0.82, ze + 1.25),
                             (APSE_R * 0.55, ze + 1.85), (APSE_R * 0.25, ze + 2.2), (0.04, ze + 2.3)],
              (ax, ay, 0), sides=12 if lod == 0 else 8, color=DOME)

    # ---- bell tower on the west gable
    sq = lambda x0, y0, x1, y1: [F(x0, y0, 0)[:2], F(x0, y1, 0)[:2], F(x1, y1, 0)[:2], F(x1, y0, 0)[:2]]
    tw = sq(TW_X - TW_W / 2, VC - TW_W / 2, TW_X + TW_W / 2, VC + TW_W / 2)
    m.prism("plaster", tw, zg + T_TOW, zg + T_BEL, color=col_t, top=False)
    # open belfry: cream prism with dark arched openings on all four sides
    bw = TW_W + 0.3
    tb = sq(TW_X - bw / 2, VC - bw / 2, TW_X + bw / 2, VC + bw / 2)
    m.prism("plaster", tb, zg + T_BEL, zg + T_COR, color=col_t, top=False)
    for i in range(4):
        wl = Wall(tb[i], tb[(i + 1) % 4], zg + T_BEL, zg + T_COR)
        arch_glass(m, wl, wl.L / 2 - 0.62, 0.25, 1.24, 1.55, 0.04, GLASS_D)
        if lod == 0:
            m.block("plaster", wl, wl.L / 2 - 0.05, 0.2, 0.1, 1.6, 0.06, 0.10, col_t)
    m.prism("plaster", [F(TW_X - bw / 2 - 0.2, VC - bw / 2 - 0.2, 0)[:2], F(TW_X + bw / 2 + 0.2, VC - bw / 2 - 0.2, 0)[:2],
                        F(TW_X + bw / 2 + 0.2, VC + bw / 2 + 0.2, 0)[:2], F(TW_X - bw / 2 - 0.2, VC + bw / 2 + 0.2, 0)[:2]],
            zg + T_COR, zg + T_COR + 0.22, color=col_t, top=True)
    # drum tier with four arched openings, second cornice, dome, cross
    dw = 2.9
    dr = sq(TW_X - dw / 2, VC - dw / 2, TW_X + dw / 2, VC + dw / 2)
    m.prism("plaster", dr, zg + T_DRUM, zg + T_DRUM_T, color=col_t, top=False)
    for i in range(4):
        wl = Wall(dr[i], dr[(i + 1) % 4], zg + T_DRUM, zg + T_DRUM_T)
        arch_glass(m, wl, wl.L / 2 - 0.45, 0.18, 0.9, 1.05, 0.04, GLASS_D)
    m.prism("plaster", [F(TW_X - dw / 2 - 0.16, VC - dw / 2 - 0.16, 0)[:2], F(TW_X + dw / 2 + 0.16, VC - dw / 2 - 0.16, 0)[:2],
                        F(TW_X + dw / 2 + 0.16, VC + dw / 2 + 0.16, 0)[:2], F(TW_X - dw / 2 - 0.16, VC + dw / 2 + 0.16, 0)[:2]],
            zg + T_DRUM_T, zg + T_DRUM_T + 0.18, color=col_t, top=True)
    m.revolve("roof_metal", [(1.62, zg + T_DRUM_T + 0.16), (1.5, zg + 14.1), (1.2, zg + 14.4),
                             (0.7, zg + 14.7), (0.22, zg + 14.95), (0.04, zg + 15.0)],
              (F(TW_X, VC, 0)[0], F(TW_X, VC, 0)[1], 0), sides=12 if lod == 0 else 8, color=DOME)
    cx, cy = F(TW_X, VC, 0)[:2]
    m.box("metal_dark", (cx, cy, zg + 15.38), (0.09, 0.09, 0.8), 0, "#2e3236")
    m.box("metal_dark", (cx, cy, zg + 15.55), (0.5, 0.09, 0.09), 0, "#2e3236")

    if lod == 0:
        # diagonal cream struts from the west facade up to the tower
        for s in (-1, 1):
            m.tube("plaster", [F(-0.10, VC + s * 5.6, zg + 6.6), F(0.95, VC + s * 1.7, zg + 9.6)],
                   0.16, sides=6, color=col_t)
        # staircase entrance on the south wall (OSM: kind=staircase, at 10.95 from u=5.31):
        # a solid concrete podium with the steps running down AWAY from the wall
        ws = Wall(F(U_WS, V_S, 0)[:2], F(U_E, V_S, 0)[:2], z0, ze)
        su = 10.95
        gb = zg - z0                                           # ground level on the wall
        m.block("concrete", ws, su - 1.2, 0, 2.4, gb + 0.30, 0, 1.15, CREAM2)        # podium, solid to the ground
        for k in range(3):                                     # steps down, away from the wall
            m.block("concrete", ws, su - 1.2, 0, 2.4, gb + 0.14 - 0.16 * k,
                    1.15 + 0.34 * k, 1.49 + 0.34 * k, "#b7b1a4")
        for s in (-1, 1):                                      # cheek walls flanking the steps
            m.block("plaster", ws, su + s * 1.32 - 0.09, 0, 0.18, gb + 0.85, 0, 2.17, CREAM2)
        m.block("plaster", ws, su - 0.75, gb + 0.30, 0.2, 2.4, 0, 0.12, CREAM2)      # door frame
        m.block("plaster", ws, su + 0.55, gb + 0.30, 0.2, 2.4, 0, 0.12, CREAM2)
        m.block("plaster", ws, su - 0.75, gb + 2.55, 1.5, 0.25, 0, 0.12, CREAM2)
        m.panel("door", ws, su - 0.55, gb + 0.30, 1.1, 2.2, 0.04, WOOD)


def arch_glass(m, w, u, v, wd, h, n, color, mat="glass", segs=6):
    """Arched dark-glass panel: rectangle + half-circle fan, n metres out."""
    rad = wd / 2
    cy = v + h - rad
    m.quad(mat, w.at(u, v, n), w.at(u + wd, v, n), w.at(u + wd, cy, n), w.at(u, cy, n), color)
    cx = u + rad
    p0 = w.at(cx, cy, n)
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        m.tri(mat, [p0, w.at(cx + rad * math.cos(a0), cy + rad * math.sin(a0), n),
                    w.at(cx + rad * math.cos(a1), cy + rad * math.sin(a1), n)], color=color)


def arch_ring(m, w, u, v, wd, h, t, n0, n1, color, mat="plaster", segs=6):
    """Arch surround: two legs + a half-ring band in front of the wall."""
    rad = wd / 2
    cy = v + h - rad
    cx = u + rad
    r1 = rad + t
    m.block(mat, w, u - t, v, t, cy - v, n0, n1, color)
    m.block(mat, w, u + rad, v, t, cy - v, n0, n1, color)
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        q = lambda rr, a, nn: w.at(cx + rr * math.cos(a), cy + rr * math.sin(a), nn)
        m.quad(mat, q(r1, a0, n1), q(r1, a1, n1), q(rad, a1, n1), q(rad, a0, n1), color)
        m.quad(mat, q(r1, a0, n0), q(r1, a0, n1), q(r1, a1, n1), q(r1, a1, n0), color)