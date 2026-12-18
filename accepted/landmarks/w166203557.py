# -*- coding: utf-8 -*-
"""Landmark: church "Sveti Velikomuchenik Mina" (St. Menas), Sofia, Slatina
(w166203557), modelled from cityphotos/w166203557_1.jpg and the survey ring.

A modest one-storey Orthodox church: rectangular hall 28.1 x 7.2 m with a
shallow segmental apse on the east end.

  * west half of the walls whitewashed plaster, east half exposed rubble
    stone (as in the photo); downpipe at the material change;
  * low gable roof of terracotta tiles: eaves 4.2 m, ridge 6.5 m, white
    eave fascia and barge boards, small dark cross on the ridge over the
    west gable;
  * west gable front: recessed round-arch portal (dark door, fanlight),
    two round-arch barred windows on either side;
  * south front: arched barred windows in the plaster part, rectangular
    white-framed windows in the stone part;
  * the apse is covered by a low tiled half-cone.

Params: wall_color (plaster), accent (stone), roof_color (tiles)."""
import math
import numpy as np
from ks import Wall, Opening

PLASTER = "#e9e6dc"     # whitewash, sun-faded white
PLASTER_D = "#d6d2c6"   # plaster in the shade / reveals
STONE = "#a59a86"       # exposed rubble stone, grey-buff
STONE_D = "#8f8574"
ROOF = "#9d7663"        # terracotta tiles, sun-faded pale earth (photo is washed out)
ROOF_D = "#7d5a49"
WHITE = "#ded7c7"       # trim: fascias, arch surrounds, frames (warm, not bright)
GLASS = "#3a424b"
IRON = "#3b3e41"        # window grilles
DOOR = "#39453c"        # dark green door leaf
CROSS = "#9a968a"       # weathered light-grey ridge cross (photo)
PIPE = "#585c60"
STEP = "#c9c4b6"

EAVE_OFF = 4.2          # top of the side walls above zg
RIDGE_OFF = 6.5         # ridge above zg
OV = 0.5                # roof overhang (deep eaves, as in the photo)
U_SPLIT = 11.5          # plaster / stone change along the hall


def _aim_tri(m, mat, a, b, c, aim, color):
    a = np.asarray(a, float); b = np.asarray(b, float); c = np.asarray(c, float)
    n = np.cross(b - a, c - a)
    m.tri(mat, np.array([a, c, b] if float(np.dot(n, np.asarray(aim, float) - a)) < 0 else [a, b, c]), None, color)


def _fan(m, mat, w, cu, cv, R, nseg, n, color):
    """Semicircular disc (arch fan) in the wall plane at offset n."""
    pts = [(cu + R * math.cos(math.pi * i / nseg), cv + R * math.sin(math.pi * i / nseg))
           for i in range(nseg + 1)]
    tri = []
    for i in range(nseg):
        tri += [w.at(cu, cv, n), w.at(pts[i][0], pts[i][1], n), w.at(pts[i + 1][0], pts[i + 1][1], n)]
    m.tri(mat, np.array(tri), None, color)


def _arc_band(m, mat, w, cu, cv, R, band, nseg, n, color):
    for i in range(nseg):
        aa, ab = math.pi * i / nseg, math.pi * (i + 1) / nseg
        p0 = (cu + R * math.cos(aa), cv + R * math.sin(aa))
        p1 = (cu + R * math.cos(ab), cv + R * math.sin(ab))
        q0 = (cu + (R + band) * math.cos(aa), cv + (R + band) * math.sin(aa))
        q1 = (cu + (R + band) * math.cos(ab), cv + (R + band) * math.sin(ab))
        m.quad(mat, w.at(*p0, n), w.at(*q0, n), w.at(*q1, n), w.at(*p1, n), color)


def _lattice(m, w, u, v, ww, rh, step=.26, n=-.045, color=IRON, wbar=.05):
    """Diamond-lattice iron grille: two families of 45-degree bars clipped to
    the rectangle (u..u+ww, v..v+rh), drawn as thin quads just inside the reveal."""
    def bar(ua, va, ub, vb):
        dx, dy = ub - ua, vb - va
        L = math.hypot(dx, dy)
        if L < 0.12:
            return
        ox, oy = -dy / L * wbar / 2, dx / L * wbar / 2
        m.quad("metal_dark", w.at(ua - ox, va - oy, n), w.at(ub - ox, vb - oy, n),
               w.at(ub + ox, vb + oy, n), w.at(ua + ox, va + oy, n), color)
    k = -int(rh / step)
    while k * step < ww:                        # lines v = u - c (slope +1)
        c = -k * step
        ua, ub = max(0.0, c), min(ww, c + rh)
        bar(u + ua, v + ua - c, u + ub, v + ub - c)
        k += 1
    k = 0
    while k * step - rh < ww:                   # lines v = c - u (slope -1)
        c = k * step
        ua, ub = max(0.0, c - rh), min(ww, c)
        bar(u + ua, v + c - ua, u + ub, v + c - ub)
        k += 1


def _arch_win(m, w, u, v, ww, rh, lod, grille=True):
    """Round-arch window: rectangle ww x rh with a semicircle on top.
    One recessed dark opening with a white plaster surround."""
    r = ww / 2.0
    H = rh + r
    if lod == 2:
        return
    m.panel("glass", w, u, v, ww, H, -.10, GLASS)
    if lod == 0:
        _arc_band(m, "plaster", w, u + r, v + rh, r + .01, .15, 8, .045, WHITE)
        m.block("plaster", w, u - .15, v, .15, rh, .02, .10, WHITE)
        m.block("plaster", w, u + ww, v, .15, rh, .02, .10, WHITE)
        m.block("plaster", w, u - .24, v - .09, ww + .48, .11, .02, .13, WHITE)
        if grille:
            _lattice(m, w, u, v, ww, rh)
    elif lod == 1 and grille:
        for k in range(1, 3):
            m.block("metal_dark", w, u + k * ww / 3 - .02, v, .04, rh + r * .7, -.04, -.01, IRON)


def _rect_win(m, w, u, v, ww, wh, lod):
    """Rectangular window with a white frame and sill (stone part)."""
    if lod == 2:
        return
    m.panel("glass", w, u, v, ww, wh, -.10, GLASS)
    if lod == 0:
        m.block("plaster", w, u - .12, v, .12, wh, .02, .08, WHITE)
        m.block("plaster", w, u + ww, v, .12, wh, .02, .08, WHITE)
        m.block("plaster", w, u - .12, v + wh, ww + .24, .12, .02, .08, WHITE)
        m.block("plaster", w, u - .18, v - .08, ww + .36, .10, .02, .12, WHITE)
        m.block("plaster", w, u + ww / 2 - .03, v, .06, wh, -.02, .03, WHITE)   # centre mullion
    elif lod == 1:
        m.block("plaster", w, u - .10, v + wh, ww + .20, .10, .02, .06, WHITE)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg = b.z0, b.zg
    EAVE, RIDGE = zg + EAVE_OFF, zg + RIDGE_OFF
    VG = zg - z0                                   # ground level in wall-v
    wallc = P.get("wall_color") or PLASTER
    stonec = P.get("accent") or STONE
    roofc = P.get("roof_color") or ROOF

    A, B = np.asarray(ring[0]), np.asarray(ring[1])
    uh = (B - A) / np.linalg.norm(B - A)
    wh = np.array([-uh[1], uh[0]])
    UC = float(np.dot(B - A, uh))                  # hall length ~28.06
    WC = float(np.dot(np.asarray(ring[11]) - A, wh))   # hall width ~7.19
    VC = WC / 2.0                                  # ridge line

    def F(u, w, z=None):
        p = A + uh * u + wh * w
        return (float(p[0]), float(p[1])) if z is None else (float(p[0]), float(p[1]), float(z))

    m.cover(b.id)

    # ------------------------------------------------------------ far away: massing only
    if lod == 2:
        m.prism("flat", ring, z0, EAVE, color=wallc, top_mat="flat", top_color=roofc)
        m.tri("flat", np.array([F(0, 0, EAVE), F(0, VC, RIDGE), F(0, WC, EAVE)]), None, wallc)
        m.quad("flat", F(-OV, -OV, EAVE), F(UC + .36, -OV, EAVE), F(UC + .36, VC, RIDGE), F(-OV, VC, RIDGE), roofc)
        m.quad("flat", F(UC + .36, WC + OV, EAVE), F(-OV, WC + OV, EAVE), F(-OV, VC, RIDGE), F(UC + .36, VC, RIDGE), roofc)
        for i in range(1, 11):                     # apse half-cone
            _aim_tri(m, "flat", F(UC + .56, VC, EAVE + 1.4), (*ring[i], EAVE), (*ring[i + 1], EAVE),
                     F(UC + 3.5, VC, EAVE - 1.5), roofc)
        return

    # ------------------------------------------------------------ walls (with openings)
    wS_a = Wall(ring[0], F(U_SPLIT, 0), z0, EAVE)              # south, plaster part
    wS_b = Wall(F(U_SPLIT, 0), ring[1], z0, EAVE)              # south, stone part
    wN_a = Wall(ring[11], F(U_SPLIT, WC), z0, EAVE)            # north, stone part (u from C)
    wN_b = Wall(F(U_SPLIT, WC), ring[12], z0, EAVE)            # north, plaster part
    wW = Wall(ring[12], ring[0], z0, EAVE)                     # west gable wall

    ops_w = [Opening(3.6 - .75, VG, 1.5, 3.25, .28)]        # portal door + fan
    ops_w += [Opening(u - .5, VG + 1.1, 1.0, 1.9, .18) for u in (1.75, 5.45)]
    ops_s = [Opening(u - .525, VG + 1.0, 1.05, 2.075, .16) for u in (3.4, 7.9)]
    ops_sn = [Opening(u - .55, VG + 1.15, 1.1, 1.6, .14) for u in (3.0, 7.5, 12.0)]
    ops_n = [Opening(u - .525, VG + 1.0, 1.05, 2.075, .16) for u in (3.6, 8.1)]
    ops_nn = [Opening(u - .55, VG + 1.15, 1.1, 1.6, .14) for u in (4.56, 9.06, 13.56)]

    m.wall("plaster", wW, ops_w, color=wallc, reveal_color=PLASTER_D)
    m.wall("plaster", wS_a, ops_s, color=wallc, reveal_color=PLASTER_D)
    m.wall("stone", wS_b, ops_sn, color=stonec, reveal_color=STONE_D)
    m.wall("stone", wN_a, ops_nn, color=STONE_D)
    m.wall("plaster", wN_b, ops_n, color=wallc, reveal_color=PLASTER_D)
    for i in range(1, 11):                                     # apse arc
        m.wall("stone", Wall(ring[i], ring[i + 1], z0, EAVE), color=STONE_D)

    # rubble-stone patches: break up the regular course texture (photo shows
    # irregular stones and mortar patches, not clean ashlar)
    if lod == 0:
        H = EAVE - z0
        for w, ops in ((wS_b, ops_sn), (wN_a, ops_nn)):
            for k in range(30):
                ww = 0.5 + r.random() * 0.7
                hh = 0.3 + r.random() * 0.25
                u = 0.3 + r.random() * max(0.0, w.L - 0.6 - ww)
                v = 0.25 + r.random() * max(0.0, H - 0.55 - hh)
                if any(u < o.u + o.w + .05 and u + ww > o.u - .05 and
                       v < o.v + o.h + .05 and v + hh > o.v - .05 for o in ops):
                    continue
                col = (STONE, STONE_D, "#b6ad99", "#8f8574")[int(r.random() * 4) % 4]
                m.quad("stone", w.at(u, v, .02), w.at(u + ww, v, .02),
                       w.at(u + ww, v + hh, .02), w.at(u, v + hh, .02), col)
        # grime / rain streaks at the base of the plaster (dirty whitewash, photo)
        for w, ops in ((wW, ops_w), (wS_a, ops_s), (wN_b, ops_n)):
            for k in range(12):
                gw = 0.7 + r.random() * 1.7
                gh = 0.3 + r.random() * 0.8
                gu = 0.2 + r.random() * max(0.0, w.L - 0.4 - gw)
                gv = VG - 0.6 + r.random() * 0.6
                if any(gu < o.u + o.w + .05 and gu + gw > o.u - .05 and
                       gv < o.v + o.h + .05 and gv + gh > o.v - .05 for o in ops):
                    continue
                col = ("#d9d3c3", "#cfc9b9", "#d4cebe")[k % 3]
                m.quad("plaster", w.at(gu, gv, .015), w.at(gu + gw, gv, .015),
                       w.at(gu + gw, gv + gh, .015), w.at(gu, gv + gh, .015), col)
    # gable triangles above the eaves (west plaster, east stone behind the apse cone)
    m.tri("plaster", np.array([F(0, 0, EAVE), F(0, VC, RIDGE), F(0, WC, EAVE)]), None, wallc)
    m.tri("stone", np.array([F(UC, 0, EAVE), F(UC, WC, EAVE), F(UC, VC, RIDGE)]), None, stonec)

    # ------------------------------------------------------------ window fills
    for u in (3.4, 7.9):
        _arch_win(m, wS_a, u - .525, VG + 1.0, 1.05, 1.55, lod)
    for u in (3.0, 7.5, 12.0):
        _rect_win(m, wS_b, u - .55, VG + 1.15, 1.1, 1.6, lod)
    for u in (3.6, 8.1):
        _arch_win(m, wN_b, u - .525, VG + 1.0, 1.05, 1.55, lod)
    for u in (4.56, 9.06, 13.56):
        _rect_win(m, wN_a, u - .55, VG + 1.15, 1.1, 1.6, lod)

    # west portal: door leaves, fanlight, surround, step
    cu = 3.6
    m.panel("door", wW, cu - .72, VG, .68, 2.5, -.16, DOOR)
    m.panel("door", wW, cu + .04, VG, .68, 2.5, -.16, DOOR)
    _fan(m, "glass", wW, cu, VG + 2.5, .73, 8, -.15, GLASS)
    if lod == 0:
        _arc_band(m, "plaster", wW, cu, VG + 2.5, .76, .17, 8, .05, WHITE)
        m.block("plaster", wW, cu - .93, VG, .17, 2.5, .02, .11, WHITE)
        m.block("plaster", wW, cu + .76, VG, .17, 2.5, .02, .11, WHITE)
        m.block("concrete", wW, cu - 1.1, VG - .24, 2.2, .24, .02, .55, STEP)   # step
    for u in (1.75, 5.45):
        _arch_win(m, wW, u - .5, VG + 1.1, 1.0, 1.4, lod)

    # downpipe at the plaster / stone change (seen in the photo)
    m.tube("metal", [F(U_SPLIT + .12, -.07, EAVE - .06), F(U_SPLIT + .12, -.07, zg - .4)], .055, 6, PIPE)

    # ------------------------------------------------------------ roof
    ye_s, ye_n = -OV, WC + OV
    m.quad("roof_tile", F(-OV, ye_s, EAVE), F(UC + .36, ye_s, EAVE), F(UC + .36, VC, RIDGE), F(-OV, VC, RIDGE), roofc)
    m.quad("roof_tile", F(UC + .36, ye_n, EAVE), F(-OV, ye_n, EAVE), F(-OV, VC, RIDGE), F(UC + .36, VC, RIDGE), roofc)
    if lod == 0:                                               # tile-course hints on the slopes
        for k in range(1, 6):
            f = k / 6.0
            zs = EAVE + (RIDGE - EAVE) * f + .015
            w1 = ye_s + (VC - ye_s) * f
            m.quad("roof_tile", F(.15, w1, zs), F(UC + .15, w1, zs), F(UC + .15, w1 + .10, zs), F(.15, w1 + .10, zs), ROOF_D)
            w2 = ye_n + (VC - ye_n) * f
            m.quad("roof_tile", F(UC + .15, w2, zs), F(.15, w2, zs), F(.15, w2 - .10, zs), F(UC + .15, w2 - .10, zs), ROOF_D)
    # eave fascias (white boards under the tile edge)
    m.quad("plaster", F(-OV, ye_s, EAVE - .26), F(UC + .36, ye_s, EAVE - .26), F(UC + .36, ye_s, EAVE), F(-OV, ye_s, EAVE), WHITE)
    m.quad("plaster", F(UC + .36, ye_n, EAVE - .26), F(-OV, ye_n, EAVE - .26), F(-OV, ye_n, EAVE), F(UC + .36, ye_n, EAVE), WHITE)
    # ridge cover
    m.box("roof_tile", F((UC + .36 - OV) / 2, VC, RIDGE + .05), (UC + .36 + OV, .32, .18),
          math.degrees(math.atan2(uh[1], uh[0])), ROOF_D)
    # west barge boards + east end closure
    m.quad("plaster", F(-OV, ye_s, EAVE), F(-OV, VC, RIDGE), F(-OV, VC, RIDGE - .26), F(-OV, ye_s, EAVE - .26), WHITE)
    m.quad("plaster", F(-OV, VC, RIDGE), F(-OV, ye_n, EAVE), F(-OV, ye_n, EAVE - .26), F(-OV, VC, RIDGE - .26), WHITE)
    # east end closure: stone, not white (the east half of the church is rubble)
    _aim_tri(m, "stone", F(UC + .36, VC, RIDGE), F(UC + .36, ye_s, EAVE), F(UC + .36, ye_n, EAVE),
             F(UC + 2.5, VC, EAVE), STONE_D)
    # apse half-cone of tiles
    apex = F(UC + .56, VC, EAVE + 1.45)
    aim = F(UC + 3.5, VC, EAVE - 1.6)
    for i in range(1, 11):
        _aim_tri(m, "roof_tile", apex, (*ring[i], EAVE), (*ring[i + 1], EAVE), aim, roofc)

    # ------------------------------------------------------------ ridge cross
    th = math.degrees(math.atan2(uh[1], uh[0]))
    cx, cy = F(.55, VC, 0)[:2]
    m.box("metal_dark", (cx, cy, RIDGE + .10), (.30, .30, .20), th, "#b9b4a8")
    m.box("metal_dark", (cx, cy, RIDGE + .60), (.07, .07, .80), th, CROSS)
    m.box("metal_dark", (cx, cy, RIDGE + .72), (.52, .07, .07), th + 90, CROSS)