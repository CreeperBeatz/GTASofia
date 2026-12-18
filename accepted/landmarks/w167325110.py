"""Св. ап. Петър и Павел (Saints Peter and Paul), Красно село — buil "Д-р Калинков".

A post-1990 neo-Byzantine parish church on its real capsule footprint
(33 x 16 m, apse R 4.05 at the east end, entrance porch bulge R 1.6 at the
west end), seen in cityphotos/w167325110_1..4.jpg:
  - white plastered body: low side-aisle ring (walls to 4.3 m) with a red
    tile pent roof rising to the main wall at 5.6 m;
  - upper storey (to the eaves 9.7 m): triplets of arched windows flanking
    the big blind triple arcade over the crossing, cornice + red dentil band;
  - octagonal drum with arched windows and red triangles, silver-grey
    hemispherical dome with cross;
  - slender white bell tower on the west end: round window, red bands,
    open belfry with colonnettes, small dome and cross (top ~21.5 m);
  - semicircular apse with half-dome; entrance porch with arched door;
  - red-brick decorative bands ("rushik" dentils, blind arch outlines,
    medallion discs, grilled round window) on the white plaster.
Params: wall_color, roof_color, accent (red bands), dome_color."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall

WHITE = "#e9e5d8"       # sun-faded white plaster
WHITE2 = "#d9d4c4"      # shaded trim
RED = "#a5483a"         # brick-red decoration
ROOF = "#9d5240"        # red tile
DOME = "#949ba0"        # silver-grey metal dome
DOME_D = "#7d848a"
GLASS = "#2f3b43"       # dark church glass
FRAME = "#e4e0d4"       # white window frame
DOOR = "#3f3428"
METAL_D = "#3a3f44"

# ---- named sizes (m above b.zg unless stated) ----
U_E, U_W = 4.08, 30.20          # east / west end wall lines (local u)
W_S, W_N = 0.0, 16.17           # south / north aisle wall lines (local w)
INSET = 2.60                    # aisle depth -> main body walls at w 2.6 / 13.57
APSE_C, APSE_R = (4.08, 8.13), 4.05
PORCH_C = (31.60, 8.05)
TOW_C, TOW_R = (31.55, 8.05), 2.0
CROSSING = (17.1, 8.08)

Z_AILO = 4.30                   # aisle wall top
Z_ROOF = 5.60                   # aisle roof meets the main wall
Z_EAVES = 9.70                  # top of the upper storey (b.z1)
Z_DB = 11.45                    # drum base top
Z_DRUM = 14.45                  # drum top / cornice
Z_DOME = 17.55                  # main dome top
T_SH = 13.60                    # tower shaft top / belfry base
T_BEL = 16.90                   # belfry top
T_CAP = 18.75                   # cap drum top
T_DOME = 20.15                  # tower dome top


def _frame(b):
    """Local frame from the minimum rotated rectangle: u runs west from the
    east end, w runs north from the south wall; origin at the SE corner."""
    poly = Polygon(b.ring)
    pts = list(poly.minimum_rotated_rectangle.exterior.coords)[:-1]
    ds = [np.asarray(pts[(i + 1) % 4]) - np.asarray(pts[i]) for i in range(4)]
    i = int(np.argmax([np.hypot(*d) for d in ds]))
    u = ds[i] / np.hypot(*ds[i])
    w = np.array([u[1], -u[0]])
    O = np.asarray(pts[i])
    cen = np.asarray(poly.centroid.coords[0])
    if np.dot(cen - O, w) < 0:
        w = -w
        O = np.asarray(pts[(i + 1) % 4])
    loc = (np.asarray(b.ring, float) - O) @ np.column_stack([u, w]).T
    return O, u, w, loc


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


def arch_ring(m, w, u, v, wd, h, t, n0, n1, color, mat="plaster", segs=7):
    """Arch surround: two legs + a half-ring band in front of the wall."""
    rad = wd / 2
    cy = v + h - rad
    cx = u + rad
    r1 = rad + t
    m.block(mat, w, u - t, v, t, cy - v, n0, n1, color)
    m.block(mat, w, u + wd, v, t, cy - v, n0, n1, color)
    for k in range(segs):
        a0, a1 = math.pi * k / segs, math.pi * (k + 1) / segs
        q = lambda rr, a, nn: w.at(cx + rr * math.cos(a), cy + rr * math.sin(a), nn)
        m.quad(mat, q(r1, a0, n1), q(r1, a1, n1), q(rad, a1, n1), q(rad, a0, n1), color)
        m.quad(mat, q(r1, a0, n0), q(r1, a0, n1), q(r1, a1, n1), q(r1, a1, n0), color)


def blind_arch(m, w, u, v, wd, h, col_r, col_w, disc=True, t=.13):
    """Blind arcade motif: white semicircle infill, red band outline,
    optional plain medallion disc in the centre (as on the aisle walls)."""
    rad = wd / 2
    cy = v + h - rad
    cx = u + rad
    arch_glass(m, w, u, v, wd, h, .035, col_w, mat="plaster", segs=7)     # white infill
    arch_ring(m, w, u, v, wd, h, t, .02, .09, col_r, mat="plaster", segs=7)
    if disc:
        pts = [w.at(cx + .55 * math.cos(a), cy + .55 * math.sin(a), .06)
               for a in np.linspace(0, 2 * math.pi, 11)[:-1]]
        for k in range(10):
            m.tri("plaster", [w.at(cx, cy, .06), pts[k], pts[(k + 1) % 10]], color=col_w)


def medallion(m, w, cu, cv, r, col_r, col_w):
    """Round motif of the aisle walls: white disc inside a thick red-brick ring."""
    a = np.linspace(0, 2 * math.pi, 13)[:-1]
    inner = [w.at(cu + r * .74 * math.cos(t), cv + r * .74 * math.sin(t), .04) for t in a]
    outer = [w.at(cu + r * math.cos(t), cv + r * math.sin(t), .07) for t in a]
    c0 = w.at(cu, cv, .03)
    for k in range(12):
        m.tri("plaster", [c0, inner[k], inner[(k + 1) % 12]], color=col_w)
        m.tri("plaster", [inner[k], outer[k], outer[(k + 1) % 12],
                          inner[k], outer[(k + 1) % 12], inner[(k + 1) % 12]], color=col_r)


def dentils(m, w, u0, u1, v, hgt, col, pitch=.42, wd=.20, n0=.02, n1=.10):
    """Row of small blocks (red dentil band under the cornice)."""
    n = max(1, int((u1 - u0) / pitch))
    p = (u1 - u0) / n
    for k in range(n):
        m.block("plaster", w, u0 + k * p + (p - wd) / 2, v, wd, hgt, n0, n1, col)


def cross(m, x, y, z, s=1.0, col=METAL_D):
    m.box("metal_dark", (x, y, z + .55 * s), (.07 * s, .07 * s, 1.1 * s), 0, col)
    m.box("metal_dark", (x, y, z + .78 * s), (.52 * s, .07 * s, .07 * s), 0, col)


def build(b, m, lod, r, P):
    O, u, w, loc = _frame(b)
    zg, z0 = b.zg, b.z0
    col_w = P.get("wall_color") or WHITE
    col_r = P.get("accent") or RED
    col_rf = P.get("roof_color") or ROOF
    col_dm = P.get("dome_color") or DOME
    F = lambda a, c, z: tuple(np.append(O + u * a + w * c, z))
    L2 = lambda a, c: tuple(O + u * a + w * c)

    def wallF(a0, c0, a1, c1, za, zb, od):
        """Wall in local frame; od = (du, dw) local outward direction."""
        p, q = F(a0, c0, 0)[:2], F(a1, c1, 0)[:2]
        wl = Wall(p, q, za, zb)
        nvd = u * od[0] + w * od[1]
        if np.dot(wl.n, nvd) < 0:
            wl = Wall(q, p, za, zb)
        return wl

    def octa(cu, cw, R, *_, rot=math.pi / 8):
        return [F(cu + R * math.cos(rot + k * math.pi / 4), cw + R * math.sin(rot + k * math.pi / 4), 0)[:2]
                for k in range(8)]

    # ================================================================ LOD 2
    if lod == 2:
        ring = [tuple(p) for p in (O + loc @ np.column_stack([u, w]).T)]
        m.prism("flat", ring, z0, zg + Z_EAVES, color=col_w, top=True)
        cx, cy = F(*CROSSING, 0)[:2]
        m.revolve("flat", [(APSE_R, zg + Z_AILO), (APSE_R * .6, zg + 6.2), (0.05, zg + 6.7)],
                  (F(*APSE_C, 0)[0], F(*APSE_C, 0)[1], 0), sides=8, color=col_dm)
        m.revolve("flat", [(3.5, zg + Z_DRUM), (2.4, zg + 16.6), (0.05, zg + Z_DOME)],
                  (cx, cy, 0), sides=8, color=col_dm)
        m.prism("flat", octa(*CROSSING, 3.6, zg + Z_EAVES, zg + Z_DRUM), zg + Z_EAVES, zg + Z_DRUM, color=col_w, top=True)
        tx, ty = F(*TOW_C, 0)[:2]
        m.prism("flat", octa(TOW_C[0], TOW_C[1], TOW_R, 0), z0, zg + T_SH, color=col_w, top=False)
        m.prism("flat", octa(TOW_C[0], TOW_C[1], TOW_R * 1.08, 0), zg + T_SH, zg + T_BEL, color=col_w, top=False)
        m.revolve("flat", [(1.7, zg + T_CAP), (0.05, zg + T_DOME)], (tx, ty, 0), sides=8, color=col_dm)
        return

    # ================================================================ LOD 1 / 0 body
    ring = [tuple(p) for p in (O + loc @ np.column_stack([u, w]).T)]
    m.prism("plaster", ring, z0, zg + Z_AILO, color=col_w, top=False)      # aisle ring walls
    m.prism("plaster", [F(U_E, INSET, 0)[:2], F(U_W, INSET, 0)[:2], F(U_W, W_N - INSET, 0)[:2], F(U_E, W_N - INSET, 0)[:2]],
            z0, zg + Z_EAVES, color=col_w, top=False)                      # main body walls
    m.polygon("roof_tile", [F(U_E, INSET, 0)[:2], F(U_W, INSET, 0)[:2], F(U_W, W_N - INSET, 0)[:2], F(U_E, W_N - INSET, 0)[:2]],
              zg + Z_EAVES, color=col_rf)                                  # upper roof deck

    # aisle pent roofs (south / north strips) + flat shoulder at the ends
    for c0, c1 in ((W_S, INSET), (W_N, W_N - INSET)):
        za, zb = (zg + Z_AILO, zg + Z_ROOF) if c0 == W_S else (zg + Z_ROOF, zg + Z_AILO)
        q = [F(U_E, c0, 0)[:2], F(U_W, c0, 0)[:2], F(U_W, c1, 0)[:2], F(U_E, c1, 0)[:2]]
        if c0 == W_S:
            m.quad("roof_tile", (*q[0], za), (*q[1], za), (*q[2], zb), (*q[3], zb), color=col_rf)
        else:
            m.quad("roof_tile", (*q[1], za), (*q[0], za), (*q[3], zb), (*q[2], zb), color=col_rf)
    m.polygon("roof_tile", [F(U_E, INSET, 0)[:2], F(U_E + 0.02, W_S, 0)[:2], F(U_E + 0.02, W_N, 0)[:2], F(U_E, W_N - INSET, 0)[:2]],
              zg + Z_ROOF - .02, color=col_rf)

    # apse: wall arc + half-dome
    ap = [tuple(loc[i]) for i in range(14, 22)]
    for i in range(len(ap) - 1):
        p, q = F(*ap[i], 0)[:2], F(*ap[i + 1], 0)[:2]
        wl = Wall(p, q, z0, zg + Z_AILO)
        if np.dot(wl.n, np.asarray(F(*APSE_C, 0)[:2]) - np.asarray([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])) < 0:
            wl = Wall(q, p, z0, zg + Z_AILO)
        m.wall("plaster", wl, color=col_w)
    ax, ay = F(*APSE_C, 0)[:2]
    m.revolve("roof_metal", [(APSE_R + .05, zg + Z_AILO + .1), (APSE_R * .92, zg + 5.1), (APSE_R * .7, zg + 5.9),
                             (APSE_R * .4, zg + 6.45), (0.05, zg + 6.7)],
              (ax, ay, 0), sides=12 if lod == 0 else 8, color=col_dm)

    # porch bulge at the west end: flat cornice cap (mostly wrapped by the tower) + arched door
    por = [tuple(loc[i]) for i in range(3, 12)]
    m.polygon("plaster", [F(*por[i], 0)[:2] for i in range(len(por))] + [F(U_W, por[-1][1], 0)[:2], F(U_W, por[0][1], 0)[:2]],
              zg + Z_AILO + .02, color=WHITE2)
    wp = wallF(U_W, 5.0, U_W, 11.05, z0, zg + Z_AILO, (1, 0))
    arch_ring(m, wp, wp.L / 2 - .68, .15, 1.36, 2.75, .16, 0, .14, col_r)
    arch_glass(m, wp, wp.L / 2 - .52, .15, 1.04, 2.55, .05, DOOR, mat="door")

    if lod == 1:
        # cheap dark glass strips + drum + tower massing
        wsup = wallF(U_E, W_S + INSET, U_W, W_S + INSET, zg + Z_ROOF, zg + Z_EAVES, (0, -1))
        m.panel("glass", wsup, 3.0, 1.0, wsup.L - 6.0, 1.6, .03, GLASS)
        wsn = wallF(U_W, W_N - INSET, U_E, W_N - INSET, zg + Z_ROOF, zg + Z_EAVES, (0, 1))
        m.panel("glass", wsn, 3.0, 1.0, wsn.L - 6.0, 1.6, .03, GLASS)
        cx, cy = F(*CROSSING, 0)[:2]
        m.prism("plaster", octa(*CROSSING, 4.3, zg + Z_EAVES, zg + Z_DB), zg + Z_EAVES, zg + Z_DB, color=col_w, top=False)
        m.prism("plaster", octa(*CROSSING, 3.55, zg + Z_DB, zg + Z_DRUM), zg + Z_DB, zg + Z_DRUM, color=col_w, top=False)
        m.revolve("roof_metal", [(3.5, zg + Z_DRUM), (2.5, zg + 16.5), (0.05, zg + Z_DOME)], (cx, cy, 0), sides=10, color=col_dm)
        tx, ty = F(*TOW_C, 0)[:2]
        m.prism("plaster", octa(*TOW_C, TOW_R, z0, zg + T_SH), z0, zg + T_SH, color=col_w, top=False)
        m.prism("plaster", octa(*TOW_C, TOW_R * 1.1, zg + T_SH, zg + T_BEL), zg + T_SH, zg + T_BEL, color=col_w, top=False)
        m.prism("plaster", octa(*TOW_C, 1.65, zg + T_BEL + .5, zg + T_CAP), zg + T_BEL + .5, zg + T_CAP, color=col_w, top=True)
        m.revolve("roof_metal", [(1.72, zg + T_CAP), (0.05, zg + T_DOME)], (tx, ty, 0), sides=10, color=col_dm)
        return

    # ================================================================ LOD 0 detail
    # ---- upper storey walls (visible above the aisle roof)
    wsup = wallF(U_E, W_S + INSET, U_W, W_S + INSET, zg + Z_ROOF, zg + Z_EAVES, (0, -1))
    wsn = wallF(U_W, W_N - INSET, U_E, W_N - INSET, zg + Z_ROOF, zg + Z_EAVES, (0, 1))
    wwe = wallF(U_W, W_S + INSET, U_W, W_N - INSET, zg + Z_ROOF, zg + Z_EAVES, (1, 0))
    wee = wallF(U_E, W_N - INSET, U_E, W_S + INSET, zg + Z_ROOF, zg + Z_EAVES, (-1, 0))
    for wl in (wsup, wsn, wwe, wee):
        m.block("plaster", wl, 0, 0, wl.L, .24, 0, .10, col_r)      # red string course at the storey base
    for wl in (wsup, wsn):
        Lw = wl.L
        # cornice + red dentil band under the eaves
        m.block("plaster", wl, 0, wl.H - .42, Lw, .42, 0, .12, WHITE2)
        dentils(m, wl, .2, Lw - .2, wl.H - .68, .24, col_r)
        # triplets of arched windows (west and east groups) + blind triple arcade (centre)
        for uc in (Lw - 6.2, 5.4):                      # window triplet groups
            for k in range(3):
                u0 = uc + k * 1.18
                arch_ring(m, wl, u0, .95, .82, 2.05, .10, 0, .10, col_r)
                arch_glass(m, wl, u0 + .08, 1.03, .66, 1.9, .04, GLASS)
                m.block("plaster", wl, u0 - .08, .82, .98, .13, 0, .16, WHITE2)
            m.block("plaster", wl, uc - .25, .70, 3.4, .12, 0, .10, WHITE2)
        for k in range(3):                              # blind triple arcade over the crossing
            u0 = Lw / 2 - 3.2 + k * 2.15
            arch_glass(m, wl, u0, .95, 1.9, 2.5, .035, col_w, mat="plaster", segs=7)
            arch_ring(m, wl, u0, .95, 1.9, 2.5, .12, .02, .09, col_r)
        m.block("plaster", wl, Lw / 2 - 3.6, .72, 7.2, .16, 0, .12, WHITE2)
    # west / east upper gables: small arched window + oculus with red ring
    for wl in (wwe, wee):
        arch_glass(m, wl, wl.L / 2 - .45, .9, .9, 1.5, .04, GLASS)
        arch_ring(m, wl, wl.L / 2 - .75, wl.H - 2.15, 1.5, 1.5, .12, .02, .10, col_r)
        arch_glass(m, wl, wl.L / 2 - .62, wl.H - 2.02, 1.24, 1.24, .04, GLASS)

    # ---- aisle walls (south / north strips + end pieces): decoration
    ws = wallF(U_W, W_S, U_E, W_S, z0, zg + Z_AILO, (0, -1))       # south aisle, u runs west->east
    wn = wallF(U_E, W_N, U_W, W_N, z0, zg + Z_AILO, (0, 1))
    for wl, sgn in ((ws, 1), (wn, 1)):
        Lw = wl.L
        vz = zg - z0
        m.block("plaster", wl, 0, vz, Lw, .5, 0, .07, "#7c4034")             # dark red-brown plinth
        m.block("plaster", wl, 0, wl.H - .26, Lw, .26, 0, .10, col_r)              # red-brick eaves band
        # entrance door near the west end (south wall)
        if sgn == 1:
            u0 = Lw - 5.2
            arch_ring(m, wl, u0, .62, 1.3, 2.7, .15, 0, .12, col_r)
            arch_glass(m, wl, u0 + .13, .62, 1.04, 2.5, .05, DOOR, mat="door")
            m.block("concrete", wl, u0 - .3, vz, 1.9, .16, 0, .78, "#b3ac9e")
            # small arched window west of the door
            arch_ring(m, wl, 1.3, 1.6, .8, 1.7, .10, 0, .10, col_r)
            arch_glass(m, wl, 1.38, 1.68, .64, 1.55, .04, GLASS)
        # blind arches with medallions + one grilled round window
        pos = [Lw - 8.0, Lw - 10.6, Lw - 13.2, Lw - 15.8, Lw - 18.4, Lw - 21.0]
        for j, u0 in enumerate(pos):
            if sgn == 1 and j == 2:                                   # grilled round window
                cxw = u0 + .85
                cvw = vz + 2.25
                pts = [wl.at(cxw + .42 * math.cos(a), cvw + .42 * math.sin(a), .05) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
                for k in range(12):
                    m.tri("glass", [wl.at(cxw, cvw, .05), pts[k], pts[(k + 1) % 12]], color=GLASS)
                for k in range(8):                                    # red ring
                    a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
                    q = lambda rr, a: wl.at(cxw + rr * math.cos(a), cvw + rr * math.sin(a), .07)
                    m.quad("plaster", q(.56, a0), q(.56, a1), q(.42, a1), q(.42, a0), color=col_r)
                for k in (-1, 0, 1):                                  # grille bars
                    m.block("metal_dark", wl, cxw + k * .18 - .02, cvw - .38, .04, .76, .06, .09, "#24292e")
            else:
                medallion(m, wl, u0 + .85, vz + 2.25, .62, col_r, col_w)
    # apse wall: two small arched windows on the arc segments nearest E-NE / E-SE
    for i in (15, 20):
        p, q = loc[i], loc[i + 1]
        wl = Wall(F(*p, 0)[:2], F(*q, 0)[:2], z0, zg + Z_AILO)
        mid = (p + q) / 2
        if np.dot(wl.n, np.asarray(F(*mid, 0)[:2]) - np.asarray(F(*APSE_C, 0)[:2])) < 0:
            wl = Wall(F(*q, 0)[:2], F(*p, 0)[:2], z0, zg + Z_AILO)
        if wl.L > 1.2:
            arch_glass(m, wl, wl.L / 2 - .3, 1.5, .6, 1.3, .04, GLASS)
            arch_ring(m, wl, wl.L / 2 - .42, 1.42, .84, 1.5, .09, 0, .08, col_r)

    # ---- eyebrow dormer on the south aisle roof (west part)
    wd = wallF(U_W - 3.2, 1.15, U_W - 5.6, 1.15, zg + Z_ROOF - .55, zg + Z_ROOF + .35, (0, -1))
    m.wall("plaster", wd, color=col_w)
    m.quad("roof_tile", (*F(U_W - 3.3, .95, 0)[:2], zg + Z_ROOF + .33), (*F(U_W - 5.5, .95, 0)[:2], zg + Z_ROOF + .33),
           (*F(U_W - 5.5, 1.35, 0)[:2], zg + Z_ROOF + .38), (*F(U_W - 3.3, 1.35, 0)[:2], zg + Z_ROOF + .38), color=col_rf)
    arch_glass(m, wd, wd.L / 2 - .3, .18, .6, .62, .04, GLASS)

    # ---- small chimney on the upper roof (east)
    m.box("plaster", F(U_E + 2.2, W_N - 4.6, zg + Z_EAVES + .5), (.7, .7, 1.0), 0, col_w)
    m.box("plaster", F(U_E + 2.2, W_N - 4.6, zg + Z_EAVES + 1.05), (.86, .86, .12), 0, WHITE2)

    # ---- drum: octagonal base with red triangles, drum with windows
    cx, cy = F(*CROSSING, 0)[:2]
    base = octa(*CROSSING, 4.30, zg + Z_EAVES, zg + Z_DB)
    m.prism("plaster", base, zg + Z_EAVES, zg + Z_DB, color=col_w, top=False)
    for i in range(8):                                   # flat red triangles on the base faces
        p, q = base[i], base[(i + 1) % 8]
        wl = Wall(p, q, zg + Z_EAVES, zg + Z_DB)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if np.dot(wl.n, np.asarray(mid) - np.asarray((cx, cy))) < 0:
            wl = Wall(q, p, zg + Z_EAVES, zg + Z_DB)
        m.tri("plaster", [wl.at(wl.L / 2 - .58, wl.H - .14, .05), wl.at(wl.L / 2 + .58, wl.H - .14, .05),
                          wl.at(wl.L / 2, .2, .05)], color=col_r)
    for k in range(8):                                   # red pyramid tents on the corners
        a = math.pi / 8 + k * math.pi / 4
        px, py = CROSSING[0] + 4.30 * math.cos(a), CROSSING[1] + 4.30 * math.sin(a)
        tip = F(px, py, zg + Z_DB + .85)
        ringk = [F(px + .55 * math.cos(a + j * math.pi / 2 + math.pi / 4), py + .55 * math.sin(a + j * math.pi / 2 + math.pi / 4), zg + Z_DB)[:2] for j in range(4)]
        for j in range(4):
            m.tri("roof_tile", [(*ringk[j], zg + Z_DB), (*ringk[(j + 1) % 4], zg + Z_DB), tip], color=col_r)
    drum = octa(*CROSSING, 3.55, zg + Z_DB, zg + Z_DRUM)
    m.prism("plaster", drum, zg + Z_DB, zg + Z_DRUM, color=col_w, top=False)
    for i in range(8):                                   # arched windows + red triangles
        wl = Wall(drum[i], drum[(i + 1) % 8], zg + Z_DB, zg + Z_DRUM)
        mid = ((drum[i][0] + drum[(i + 1) % 8][0]) / 2, (drum[i][1] + drum[(i + 1) % 8][1]) / 2)
        if np.dot(wl.n, np.asarray(mid) - np.asarray(F(*CROSSING, 0)[:2])) < 0:
            wl = Wall(drum[(i + 1) % 8], drum[i], zg + Z_DB, zg + Z_DRUM)
        arch_ring(m, wl, wl.L / 2 - .42, .55, .84, 2.1, .09, 0, .09, FRAME, mat="plaster")
        arch_glass(m, wl, wl.L / 2 - .34, .63, .68, 1.94, .05, GLASS)
        m.tri("plaster", [wl.at(wl.L / 2 - .30, .18, .04), wl.at(wl.L / 2 + .30, .18, .04), wl.at(wl.L / 2, -.28, .04)], color=col_r)
    m.prism("plaster", octa(*CROSSING, 3.80, zg + Z_DRUM, zg + Z_DRUM + .26), zg + Z_DRUM, zg + Z_DRUM + .26, color=WHITE2, top=True)
    m.revolve("roof_metal", [(3.52, zg + Z_DRUM + .2), (3.42, zg + 15.3), (3.05, zg + 16.2), (2.4, zg + 16.95),
                             (1.3, zg + Z_DOME - .25), (.05, zg + Z_DOME)],
              (cx, cy, 0), sides=16 if lod == 0 else 10, color=col_dm)
    m.revolve("metal_dark", [(.30, zg + Z_DOME - .05), (.16, zg + Z_DOME + .25), (.03, zg + Z_DOME + .3)],
              (cx, cy, 0), sides=8, color=METAL_D)
    cross(m, cx, cy, zg + Z_DOME + .28, .9)

    # ---- bell tower (shaft tapers towards the belfry)
    tx, ty = F(*TOW_C, 0)[:2]
    m.prism("plaster", octa(*TOW_C, 2.15), z0, zg + 7.0, color=col_w, top=False)
    bot, top = octa(*TOW_C, 2.15), octa(*TOW_C, 1.92)
    for i in range(8):
        p, q, P, Q = bot[i], bot[(i + 1) % 8], top[i], top[(i + 1) % 8]
        wl = Wall(p, q, 0, 1)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if np.dot(wl.n, np.asarray(mid) - np.asarray((tx, ty))) < 0:
            p, q, P, Q = q, p, Q, P
        m.quad("plaster", (*p, zg + 7.0), (*q, zg + 7.0), (*Q, zg + T_SH), (*P, zg + T_SH))
    m.polygon("plaster", top, zg + T_SH, color=col_w)
    # round window on the south face of the shaft
    wsht = Wall(F(TOW_C[0] - .75, TOW_C[1] - 1.93, 0)[:2], F(TOW_C[0] + .75, TOW_C[1] - 1.93, 0)[:2], zg + 8.6, zg + 11.2)
    midw = F(TOW_C[0], TOW_C[1] - 1.93, 0)[:2]
    if np.dot(wsht.n, np.asarray(midw) - np.asarray((tx, ty))) < 0:
        wsht = Wall(wsht.q, wsht.p, zg + 8.6, zg + 11.2)
    pts = [wsht.at(wsht.L / 2 + .45 * math.cos(a), 1.5 + .45 * math.sin(a), .06) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
    for k in range(12):
        m.tri("glass", [wsht.at(wsht.L / 2, 1.5, .06), pts[k], pts[(k + 1) % 12]], color=GLASS)
    for k in range(8):
        a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        q = lambda rr, a: wsht.at(wsht.L / 2 + rr * math.cos(a), 1.5 + rr * math.sin(a), .08)
        m.quad("plaster", q(.62, a0), q(.62, a1), q(.45, a1), q(.45, a0), color=col_r)
    # red band below the belfry
    m.prism("plaster", octa(*TOW_C, TOW_R * 1.05, zg + 12.9, zg + 13.15), zg + 12.9, zg + 13.15, color=col_r, top=False)
    # belfry: open arcade with colonnettes, dark inside
    m.prism("plaster", octa(*TOW_C, TOW_R * .8, zg + T_SH, zg + T_BEL), zg + T_SH, zg + T_BEL, color="#c9c3b4", top=False)
    bel = octa(*TOW_C, TOW_R * 1.08, zg + T_SH, zg + T_BEL)
    for i in range(8):
        wl = Wall(bel[i], bel[(i + 1) % 8], zg + T_SH, zg + T_BEL)
        mid = ((bel[i][0] + bel[(i + 1) % 8][0]) / 2, (bel[i][1] + bel[(i + 1) % 8][1]) / 2)
        if np.dot(wl.n, np.asarray(mid) - np.asarray(F(*TOW_C, 0)[:2])) < 0:
            wl = Wall(bel[(i + 1) % 8], bel[i], zg + T_SH, zg + T_BEL)
        arch_ring(m, wl, wl.L / 2 - .52, .25, 1.04, 2.6, .10, 0, .10, col_w, mat="plaster")
        arch_glass(m, wl, wl.L / 2 - .42, .25, .84, 2.4, .03, "#1d2329")
    m.prism("plaster", octa(*TOW_C, TOW_R * 1.22, zg + T_BEL, zg + T_BEL + .3), zg + T_BEL, zg + T_BEL + .3, color=WHITE2, top=True)
    # red scallop band, low cap drum, small dome, cross
    m.prism("plaster", octa(*TOW_C, TOW_R * 1.02, zg + T_BEL + .3, zg + T_BEL + .62), zg + T_BEL + .3, zg + T_BEL + .62, color=col_r, top=False)
    m.prism("plaster", octa(*TOW_C, 1.55, zg + T_BEL + .62, zg + T_BEL + 1.0), zg + T_BEL + .62, zg + T_BEL + 1.0, color=col_w, top=False)
    m.revolve("roof_metal", [(1.68, zg + T_BEL + .98), (1.56, zg + 18.6), (1.18, zg + 19.2), (.65, zg + 19.6), (.05, zg + T_DOME - .3)],
              (tx, ty, 0), sides=12, color=col_dm)
    m.revolve("metal_dark", [(.14, zg + T_DOME - .35), (.05, zg + T_DOME - .05)], (tx, ty, 0), sides=6, color=METAL_D)
    cross(m, tx, ty, zg + T_DOME - .1, .75)