# w219872353 - Embassy of the Holy See (Нунцийство / Посолство на Ватикана), Sofia
# Interwar villa (1930s): two storeys + attic over a high ground floor, pale yellow
# plaster with grey string courses, brown wooden muntin windows, white pilasters on
# the first floor, a chamfered south-west corner bay with wrap-around glazing, and
# the yellow-and-black garden wall with gate along the street.  Photo: cityphotos/
# w219872353_1.jpg (view from the south-west street).
#
# Local frame: origin at ring vertex r1 (the south-west corner of the main block),
# u = east-south-east along the south facade, v = north into the plot.
#   r0(0,13.53) r1(0,0) r2(15.5,0) r3(15.49,-2.55) r4(22.79,-2.55) r5(22.79,13.54)

import math
import numpy as np

from ks.mesh import Wall

# ---------------------------------------------------------------- local frame
_O = np.array([3602.48, 2215.11])
_U = np.array([0.991, 0.134])
_V = np.array([-0.133, 0.991])


def P2(u, v):
    p = _O + _U * u + _V * v
    return (float(p[0]), float(p[1]))


ZG = 0.0            # ground level, set in build()


def W2(u0, v0, u1, v1, z0, z1):
    """Wall in local coords; z values are metres above ground."""
    return Wall(P2(u0, v0), P2(u1, v1), ZG + z0, ZG + z1)


# ---------------------------------------------------------------- colours
WALL = "#e7d7a0"      # pale sun-faded yellow plaster
TRIM = "#f2eee1"      # whitish trim: pilasters, architraves
GREY = "#a8a49a"      # string courses, plinth, cornice
BROWN = "#6a4a32"     # wooden window frames
GLASS_D = "#39434c"   # sky-reflecting glass
GRILLE = "#26282b"    # security grilles
ROOF = "#5a5751"      # dusty grey flat roof (lighter: reads as concrete from above)
STONE = "#8f8d85"     # coping stones, pier caps
RAIL = "#232527"      # black iron railing
WALLC = [WALL]        # per-flat colour patches read from these

# ---------------------------------------------------------------- levels
PLINTH_T = 0.55       # grey plinth 0 .. 0.55
GF_T = 3.70           # top of ground floor
STR0, STR1 = 3.70, 4.05       # grey string course between floors
F1_V0, F1_H = 4.35, 2.95      # tall first-floor windows
BND0, BND1 = 7.45, 7.75       # thin band above F1
F2_V0, F2_H = 8.05, 2.00      # second-floor windows
COR0, COR1 = 10.45, 11.00     # main cornice
ATT_TOP = 12.15               # attic storey top (set back)
CAP1 = 12.37                  # thin roof cap
BAY_W = 2.10                  # chamfered corner bay size
BAY_D = 0.30                  # how far the bay projects


# ---------------------------------------------------------------- helpers
def win(m, w, uc, v0, wd, h, grille=False, nb=.02):
    """Window on wall surface: glass, brown frame, muntins, grey architrave + sill."""
    m.panel("glass", w, uc - wd / 2, v0, wd, h, nb, GLASS_D)
    # brown frame
    m.panel("wood", w, uc - wd / 2 - .07, v0 - .07, wd + .14, .07, nb + .025, BROWN)
    m.panel("wood", w, uc - wd / 2 - .07, v0 + h, wd + .14, .07, nb + .025, BROWN)
    m.panel("wood", w, uc - wd / 2 - .07, v0, .07, h, nb + .025, BROWN)
    m.panel("wood", w, uc + wd / 2, v0, .07, h, nb + .025, BROWN)
    # muntin grid: 2 columns x 3 rows
    m.panel("wood", w, uc - .024, v0, .048, h, nb + .03, BROWN)
    for t in (1 / 3, 2 / 3):
        m.panel("wood", w, uc - wd / 2, v0 + h * t, wd, .048, nb + .03, BROWN)
    # light architrave + projecting sill
    m.panel("plaster", w, uc - wd / 2 - .2, v0 - .06, wd + .4, .1, nb + .012, TRIM)
    m.panel("plaster", w, uc - wd / 2 - .2, v0 + h + .03, wd + .4, .12, nb + .012, TRIM)
    m.panel("plaster", w, uc - wd / 2 - .2, v0 - .06, .2, h + .21, nb + .012, TRIM)
    m.panel("plaster", w, uc + wd / 2, v0 - .06, .2, h + .21, nb + .012, TRIM)
    m.block("stone", w, uc - wd / 2 - .26, v0 - .18, wd + .52, .12, .0, .1, STONE)
    if grille:
        for k in range(4):
            u = uc - wd / 2 + (k + .5) * wd / 4
            m.panel("metal_dark", w, u - .016, v0 - .05, .032, h + .1, nb + .055, GRILLE)
        for t in (.15, .5, .85):
            m.panel("metal_dark", w, uc - wd / 2 - .05, v0 + h * t, wd + .1, .032, nb + .055, GRILLE)


def pilaster(m, w, u, v0, v1, wd=.26, n0=.015, n1=.07, color=TRIM):
    m.block("plaster", w, u - wd / 2, v0, wd, v1 - v0, n0, n1, color)
    m.block("plaster", w, u - wd / 2 - .05, v1 - .1, wd + .1, .1, n0, n1 + .02, color)


def band(m, w, v0, v1, n0, n1, color, u0=None, u1=None, mat="plaster"):
    """Horizontal band across the (sub)wall."""
    a = 0.0 if u0 is None else u0
    b = w.L if u1 is None else u1
    m.block(mat, w, a, v0, b - a, v1 - v0, n0, n1, color)


def quoins(m, w, u_edge, v0, v1, right=True, step=.5, bw=.7, color=TRIM):
    """Grooved quoin strips along a wall edge."""
    v = v0
    k = 0
    while v < v1 - .1:
        b = bw if k % 2 == 0 else bw * .55
        u = u_edge if right else u_edge - b
        m.block("plaster", w, u, v, b, step - .06, .015, .06, color)
        v += step
        k += 1


def attic_windows(m, w, centers, v0=11.12, wd=1.05, h=.95):
    """Attic-storey windows. They must stand PROUD of the attic band block
    (n up to .02): anything at n<=.02 is hidden behind the band face. Dark
    glass, white architrave and a small stone sill read even from above."""
    for uc in centers:
        m.panel("glass", w, uc - wd / 2, v0, wd, h, .03, "#1e242b")
        m.panel("wood", w, uc - .022, v0, .044, h, .042, BROWN)
        m.panel("plaster", w, uc - wd / 2 - .09, v0 - .06, wd + .18, .08, .05, TRIM)
        m.panel("plaster", w, uc - wd / 2 - .09, v0 + h - .02, wd + .18, .08, .05, TRIM)
        m.panel("plaster", w, uc - wd / 2 - .09, v0 - .06, .09, h + .12, .05, TRIM)
        m.panel("plaster", w, uc + wd / 2, v0 - .06, .09, h + .12, .05, TRIM)
        m.block("stone", w, uc - wd / 2 - .15, v0 - .15, wd + .3, .07, .04, .1, STONE)


def railing(m, p0, p1, zb, h=.78, step=.21, post_step=3.1):
    """Black iron railing on top of the garden wall, local coords."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    w = W2(p0[0], p0[1], p1[0], p1[1], zb - .1, zb + h + .1)
    m.block("rail", w, 0, h - .07, L, .07, -.025, .025, RAIL)      # top rail
    m.block("rail", w, 0, h * .5, L, .045, -.02, .02, RAIL)        # mid rail
    m.block("rail", w, 0, .02, L, .05, -.025, .025, RAIL)          # bottom rail
    n = max(2, int(L / step))
    for k in range(n + 1):
        u = k * L / n
        m.block("rail", w, u - .026, 0, .052, h, -.022, .022, RAIL)
    n = max(1, int(L / post_step))
    for k in range(n + 1):
        u = min(max(k * L / n, .12), L - .12)
        m.block("stone", w, u - .17, -.02, .34, .9, -.22, .22, STONE)


def gwall(m, ua, va, ub, vb):
    """Garden-wall segment: yellow body, grey coping."""
    w = W2(ua, va, ub, vb, -0.8, 1.0)
    m.block("plaster", w, 0, .8, w.L, 1.0, -.12, .12, WALL)
    m.block("stone", w, -.02, 1.8, w.L + .04, .12, -.17, .17, STONE)
    m.block("plaster", w, 0, .8, w.L, .18, -.14, .14, GREY)       # skirting


def pier(m, u, v):
    w = W2(u - .23, v - .23, u + .23, v + .23, -0.8, 1.3)
    m.block("plaster", w, 0, .8, w.L, 1.3, -.15, .15, WALL)
    m.block("stone", w, -.04, 2.1, w.L + .08, .1, -.19, .19, STONE)


def gate(m, ua, va, ub, vb):
    """Black leaf gate with a spear tip rail."""
    w = W2(ua, va, ub, vb, -0.05, 1.55)
    m.block("metal_dark", w, .06, .08, w.L - .12, .06, -.02, .02, RAIL)
    m.block("metal_dark", w, .06, 1.28, w.L - .12, .07, -.02, .02, RAIL)
    n = max(3, int(w.L / .22))
    for k in range(n + 1):
        u = .06 + k * (w.L - .12) / n
        m.block("metal_dark", w, u - .015, .08, .03, 1.27, -.02, .02, RAIL)
        m.tri("metal_dark", [w.at(u, 1.35), w.at(u - .05, 1.35), w.at(u, 1.52)], None, RAIL)
        m.tri("metal_dark", [w.at(u, 1.35), w.at(u + .05, 1.35), w.at(u, 1.52)], None, RAIL)


# ---------------------------------------------------------------- the building
def build(b, m, lod, r, P):
    global WALL, ZG
    ring = [tuple(p) for p in b["ring"]]
    z0, zg = b.z0, b.zg
    col_w = P.get("wall_color") or WALL
    col_t = P.get("accent") or TRIM
    col_r = P.get("roof_color") or ROOF
    WALL = col_w
    ZG = zg
    m.cover(b["id"])

    # ---- lod2: one flat mass
    if lod == 2:
        m.prism("flat", ring, z0, zg + COR1 - .3, color=col_w, top=False)
        m.polygon("flat", ring, zg + COR1 - .35, color=col_w)
        return

    def G(v):                     # local height -> world z
        return zg + v

    # ---- body + roof
    m.prism("plaster", ring, z0, G(COR1), color=col_w, top=False)
    m.polygon("roof_bitumen", ring, G(ATT_TOP - .05), color=col_r)

    # ---- facades (local frame): (u0,v0)-(u1,v1), inward normal (local)
    faces = [
        ((0.0, 0.0), (15.5, 0.0), (0.0, 1.0)),        # south
        ((15.49, -2.55), (22.79, -2.55), (0.0, 1.0)),  # wing south
        ((22.79, -2.55), (22.79, 13.54), (-1.0, 0.0)),  # wing east
        ((22.79, 13.54), (0.0, 13.53), (0.0, -1.0)),  # north
        ((0.0, 13.53), (0.0, 0.0), (1.0, 0.0)),       # west
    ]
    walls = []
    for (u0, v0), (u1, v1), (iu, iv) in faces:
        walls.append((W2(u0, v0, u1, v1, 0.0, COR1),
                      (_U[0] * iu + _V[0] * iv, _U[1] * iu + _V[1] * iv)))

    # ---- plinth + string courses + cornice on every face
    for w, _ in walls:
        band(m, w, 0.0, PLINTH_T, .0, .06, GREY, mat="plaster_rough")
        band(m, w, STR0, STR1, .0, .09, GREY)
        band(m, w, BND0, BND1, .0, .06, GREY)
        band(m, w, 10.05, COR0, .0, .1, col_w)                     # frieze
        band(m, w, COR0, COR1, .0, .2, TRIM)                       # cornice
    if lod == 0:
        for w, _ in walls:
            band(m, w, COR0 - .14, COR0, .0, .12, GREY)            # cornice shadow line
            nd = int(w.L / .55)
            for k in range(nd + 1):                                # cornice dentils
                u = min(max(k * .55 - .07, .02), w.L - .16)
                m.block("plaster", w, u, COR0 + .04, .14, .12, .2, .26, TRIM)

    # ---- windows per face
    plan = {
        # (bays, F1 width, F2 width, start margin, end margin)
        0: (4, 1.30, 1.18, 2.2, 0.0),     # south: starts behind the corner bay
        1: (1, 1.30, 1.18, 0.0, 0.0),     # wing south (door at its east end)
        2: (5, 1.22, 1.12, 0.0, 0.0),     # wing east
        3: (7, 1.15, 1.05, 0.0, 0.0),     # north
        4: (3, 1.22, 1.12, 0.0, 2.3),     # west: ends behind the corner bay
    }
    for i, (w, _) in enumerate(walls):
        nb, w1, w2, u_s, u_e = plan[i]
        s = (w.L - u_s - u_e) / nb
        for k in range(nb):
            uc = u_s + (k + .5) * s
            if lod == 0:
                win(m, w, uc, .95, 1.15, 1.95, grille=True)
                win(m, w, uc, F1_V0, w1, F1_H)
                win(m, w, uc, F2_V0, w2, F2_H)
                if i in (0, 2, 4):        # pilaster strips between F1 windows
                    for t in range(1, nb):
                        pilaster(m, w, u_s + t * s, STR1, BND0)
            else:
                m.panel("glass", w, uc - w1 / 2, F1_V0, w1, F1_H, .02, GLASS_D)
                m.panel("glass", w, uc - w2 / 2, F2_V0, w2, F2_H, .02, GLASS_D)
                m.panel("glass", w, uc - .57, .95, 1.15, 1.95, .02, "#2c3238")

    # ---- quoins on the outer corners
    if lod == 0:
        quoins(m, walls[1][0], .06, PLINTH_T + .1, COR0 - .2)
        quoins(m, walls[1][0], walls[1][0].L - .06, PLINTH_T + .1, COR0 - .2, right=False)
        quoins(m, walls[2][0], walls[2][0].L - .06, PLINTH_T + .1, COR0 - .2, right=False)
        quoins(m, walls[3][0], .06, PLINTH_T + .1, COR0 - .2)
        quoins(m, walls[4][0], .06, PLINTH_T + .1, COR0 - .2)

    # ---- attic storey (set back) + cap + small windows
    for w, (iu, iv) in walls:
        aw = Wall((w.p[0] + iu * .10, w.p[1] + iv * .10),
                  (w.q[0] + iu * .10, w.q[1] + iv * .10),
                  G(0), G(ATT_TOP))
        band(m, aw, COR1, ATT_TOP, .0, .02, col_w)
        if lod == 0:
            nb = max(2, int(aw.L / 3.1))
            attic_windows(m, aw, [(k + .5) * aw.L / nb for k in range(nb)])
        band(m, w, ATT_TOP, CAP1, .0, .09, STONE)                     # roof cap (grey coping)

    # ---- chamfered SW corner bay with wrap-around glazing
    bx0 = BAY_W - BAY_D                        # 1.80
    bay_ring = [P2(BAY_W, 0), P2(bx0, -BAY_D), P2(-BAY_D, bx0), P2(0, BAY_W)]
    m.prism("plaster", bay_ring, z0, G(ATT_TOP), color=col_w, top=False)
    bwS = W2(bx0, -BAY_D, BAY_W, 0.0, 0.0, ATT_TOP)      # small S return
    bwW = W2(-BAY_D, BAY_W, 0.0, bx0, 0.0, ATT_TOP)      # small W return
    bwC = W2(-BAY_D, bx0, bx0, -BAY_D, 0.0, ATT_TOP)     # chamfer face
    for w in (bwS, bwW, bwC):
        band(m, w, 0.0, PLINTH_T, .0, .06, GREY, mat="plaster_rough")
        band(m, w, STR0, STR1, .0, .09, GREY)
        band(m, w, BND0, BND1, .0, .06, GREY)
        band(m, w, 10.05, COR0, .0, .1, col_w)
        band(m, w, COR0, COR1, .0, .2, TRIM)
        band(m, w, COR1, ATT_TOP, .0, .06, col_w)
        band(m, w, ATT_TOP, CAP1, .0, .09, STONE)
    if lod == 0:
        # two tall glazed openings on the chamfer face, one on each return
        for uc, wd in ((bwC.L * .3, 1.05), (bwC.L * .72, 1.05)):
            win(m, bwC, uc, F1_V0 - .1, wd, F1_H + .2)
            win(m, bwC, uc, F2_V0 - .05, wd - .1, F2_H + .1)
        win(m, bwS, bwS.L / 2, F1_V0 - .1, .95, F1_H + .2)
        win(m, bwW, bwW.L / 2, F1_V0 - .1, .95, F1_H + .2)
        quoins(m, bwC, .05, PLINTH_T + .1, COR0 - .2)
        quoins(m, bwC, bwC.L - .05, PLINTH_T + .1, COR0 - .2, right=False)
        # brown posts framing the glazed bay corners
        for w, u in ((bwS, .04), (bwW, bwW.L - .12)):
            m.block("wood", w, u, F1_V0 - .12, .1, F2_V0 + F2_H + .1 - F1_V0, .02, .1, BROWN)
    else:
        m.panel("glass", bwC, bwC.L * .18, F1_V0, bwC.L * .64, F1_H, .02, GLASS_D)
        m.panel("glass", bwC, bwC.L * .18, F2_V0, bwC.L * .64, F2_H, .02, GLASS_D)

    # ---- entrance door on the wing-south face (east end) + steps
    wE = walls[1][0]
    if lod == 0:
        uc = wE.L - 1.6
        m.panel("door", wE, uc - .62, .55, 1.24, 2.5, .02, "#4a3826")
        m.panel("plaster", wE, uc - .8, .55, .18, 2.68, .03, TRIM)
        m.panel("plaster", wE, uc + .62, .55, .18, 2.68, .03, TRIM)
        m.panel("plaster", wE, uc - .8, 3.23, 1.6, .2, .03, TRIM)
        m.block("stone", wE, uc - 1.1, .0, 2.2, .22, .0, .95, STONE)
        m.block("stone", wE, uc - .9, .22, 1.8, .33, .0, .78, STONE)

    # ---- chimneys on the roof
    for u, v in ((4.2, 9.5), (12.5, 4.0), (20.0, 8.0)):
        m.box("plaster", (*P2(u, v), G(ATT_TOP + .55)), (.7, .5, 1.1),
              rot=math.degrees(math.atan2(_U[1], _U[0])), color=col_w)
        m.box("stone", (*P2(u, v), G(ATT_TOP + 1.14)), (.82, .62, .12),
              rot=math.degrees(math.atan2(_U[1], _U[0])), color=STONE)

    # ---- garden wall along the street (south) + west return, gate at west
    if lod >= 1:
        # south run: gate opening u 0.4 .. 3.0
        gwall(m, -2.7, -2.7, 0.4, -2.7)
        gwall(m, 3.0, -2.7, 23.3, -2.7)
        railing(m, (0.4, -2.7), (3.0, -2.7), 1.12, h=.66)
        railing(m, (3.0, -2.7), (23.3, -2.7), 1.12)
        gate(m, 0.4, -2.7, 3.0, -2.7)
        # west return
        gwall(m, -2.7, -2.7, -2.7, 7.0)
        railing(m, (-2.7, -2.7), (-2.7, 7.0), 1.12)
        for u, v in ((0.4, -2.7), (3.0, -2.7), (9.6, -2.7), (16.2, -2.7),
                     (23.3, -2.7), (-2.7, 7.0), (-2.7, 2.15)):
            pier(m, u, v)
    else:
        w = W2(-2.82, -2.82, 23.42, -2.58, -0.8, 1.12)
        m.block("plaster", w, 0, 0, w.L, 1.92, -.12, .12, col_w)

