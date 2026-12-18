# -*- coding: utf-8 -*-
"""Landmark: church Св. Св. Кирил и Методий, Красно село (w117688324).

From the reference photo (photos/wikimedia/088.jpg) and the survey ring:
a small red-brick Orthodox church, hall 15.3 x 8.4 m with a polygonal apse
on the east, seen from the west (Царица Елеонора):

  * red brick walls, warm-white concrete trim, reddish stone plinth;
  * the west facade carries a huge white pointed-arch band from the ground
    up into the gable; inside it a recessed bay with a tall arched window,
    a wooden arched double door with fanlight, and tall arched windows in
    the side bays; an icon niche in the gable;
  * gable roof (grey metal) with white barge boards and dark struts under
    the overhang; the ridge runs east-west;
  * the apse is covered by a half-dome of dark metal whose flat side meets
    the east gable;
  * a white bell tower rises from the middle of the gable: shaft, open
    belfry on four posts, cornice, dark dome and a cross - the highest point;
  * white round-arch portal frames stand free along both side walls;
  * paved terrace one step up, with a step down at the portal.

Ring orientation: edges 0+1 = west facade (one merged wall), 2 = south,
12 = north, 3..11 = apse.  Wall-local v is measured from b.z0.
"""
import math
import numpy as np
from ks import Wall, Opening

# ---- colours (muted, from the photo) ----
BRICK = "#a05a40"        # hall brick, sun-faded red
BRICK2 = "#96523c"       # apse brick, in the shade
BRICK_D = "#8a4a34"      # brick arch bands
WHITE = "#e0dacc"        # concrete trim, warm white
WHITE2 = "#cfc6b4"       # trim in the shade
PLINTH = "#a1766a"       # pink granite rubble plinth
ROOF = "#596063"         # dark grey sheet metal
ROOF_D = "#494f52"
DOME = "#42484a"         # dark painted metal: tower and apse dome
CROSS = "#3a3f41"
GLASS = "#39424c"        # dark window glass
WOOD = "#7a5230"         # the door
ICON = "#8a4a3a"
GOLD = "#c9a227"
TERRA = "#b6afa2"
KERB = "#a49c8e"
STEP = "#aca89e"

# ---- heights (absolute z, metres) ----
T_OFF = 0.15             # terrace above zg
EAVE_OFF = 5.9           # top of the side walls above zg
RIDGE_OFF = 9.2          # ridge / gable apex above zg

U_C = 0.0                # set in build(): centre of the west facade


def _fan(m, mat, w, cu, cv, R, a0, a1, nseg, n, color):
    """Triangle fan in the wall plane at offset n (semicircles, oculi)."""
    pts = [(cu + R * math.cos(math.radians(a0 + (a1 - a0) * i / nseg)),
            cv + R * math.sin(math.radians(a0 + (a1 - a0) * i / nseg)))
           for i in range(nseg + 1)]
    tri = []
    for i in range(nseg):
        tri += [w.at(cu, cv, n), w.at(pts[i][0], pts[i][1], n),
                w.at(pts[i + 1][0], pts[i + 1][1], n)]
    m.tri(mat, np.array(tri), None, color)


def _arc_band(m, mat, w, cu, cv, R, band, a0, a1, nseg, n, color):
    """Band of stone following an arc: inner radius R, outer R+band."""
    for i in range(nseg):
        aa = math.radians(a0 + (a1 - a0) * i / nseg)
        ab = math.radians(a0 + (a1 - a0) * (i + 1) / nseg)
        p0 = (cu + R * math.cos(aa), cv + R * math.sin(aa))
        p1 = (cu + R * math.cos(ab), cv + R * math.sin(ab))
        q0 = (cu + (R + band) * math.cos(aa), cv + (R + band) * math.sin(aa))
        q1 = (cu + (R + band) * math.cos(ab), cv + (R + band) * (math.sin(ab)))
        m.quad(mat, w.at(*p0, n), w.at(*q0, n), w.at(*q1, n), w.at(*p1, n),
               color)


def _pointed(m, mat, w, cu, cv, s, ha, band, n, color, nseg=7):
    """Pointed (Gothic) arch band standing on legs at cu +- s, apex ha above
    the springing line cv.  Two arcs of radius R = s + c0."""
    c0 = (ha * ha - s * s) / (2 * s)
    R = s + c0
    ath = math.degrees(math.atan2(ha, c0))
    _arc_band(m, mat, w, cu - c0, cv, R, band, 0.0, ath, nseg, n, color)
    _arc_band(m, mat, w, cu + c0, cv, R, band, 180.0 - ath, 180.0, nseg, n,
              color)


def _arch_win(m, w, u, v, ww, wh, lod, frame=WHITE, glass=GLASS, detail=True,
              mat="glass"):
    """Arched window: ww wide, rectangular part wh-ww/2 high, semicircle on
    top.  Glass recessed-looking (2-3 cm off the wall), frame proud."""
    r = ww / 2.0
    rh = wh - r
    if lod == 2:
        return
    if lod == 1:
        m.panel(mat, w, u, v, ww, wh, .03, glass)
        return
    m.panel(mat, w, u, v, ww, rh, .03, glass)
    _fan(m, mat, w, u + r, v + rh, r, 0, 180, 7, .03, glass)
    if detail:
        ab = 8
        _arc_band(m, "stone", w, u + r, v + rh, r, .15, 0, 180, ab, .05,
                  frame)
        m.block("stone", w, u - .15, v, .15, rh, .02, .09, frame)
        m.block("stone", w, u + ww, v, .15, rh, .02, .09, frame)
        m.block("stone", w, u - .22, v - .06, ww + .44, .1, 0, .12, frame)


def _half_dome(m, mat, cx, cy, z, R, kx, hprof, sides, color):
    """Half-dome over the apse: the east half (angles -90..90), squashed by
    kx in x so it meets the apse depth; the west half is the nave gable."""
    rings = []
    for (s, h) in hprof:
        pts = [(cx + R * kx * s * math.cos(math.radians(-90 + 180 * i / sides)),
                cy + R * s * math.sin(math.radians(-90 + 180 * i / sides)),
                z + h) for i in range(sides + 1)]
        rings.append(pts)
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for i in range(sides):
            m.quad(mat, a[i], a[i + 1], b[i + 1], b[i], color)


def build(b, m, lod, r, P):
    ring = b.ring
    z0, zg, z1 = b.z0, b.zg, b.z1
    T = zg + T_OFF
    EAVE = zg + EAVE_OFF
    RIDGE = zg + RIDGE_OFF
    base = P.get("wall_color") or BRICK
    trim = P.get("accent") or WHITE
    roofc = P.get("roof_color") or ROOF
    r0, r2, r3, r12 = ring[0], ring[2], ring[3], ring[12]
    apse = ring[3:12]
    wW = Wall(r0, r2, z0, RIDGE)          # west facade, gable included
    wS = Wall(r2, r3, z0, EAVE)           # south side
    wN = Wall(r12, r0, z0, EAVE)          # north side
    vT = T - z0                           # terrace, wall-local
    Lw = wW.L
    cu = Lw / 2.0                         # centre of the west facade
    # apse dome axis: middle of the hall's east end
    ex = (r3[0] + r12[0]) / 2.0
    ey = (r3[1] + r12[1]) / 2.0
    R_apse = math.dist(r3, r12) / 2.0

    # ---------------------------------------------------------------- walls
    if lod == 2:
        m.wall("flat", wW, color=base)
        m.wall("flat", wS, color=base)
        m.wall("flat", wN, color=base)
        for i in range(3, 12):
            m.wall("flat", Wall(ring[i], ring[i + 1], z0, EAVE), color=BRICK2)
        m.polygon("flat", [r0, r2, r3, r12], EAVE, (), roofc)
        m.prism("flat", [(ex - .85, ey - .85), (ex + .85, ey - .85),
                         (ex + .85, ey + .85), (ex - .85, ey + .85)],
                RIDGE - 2.0, RIDGE + 3.4, color=WHITE)
        m.revolve("flat", [(1.0, 0), (.04, 1.5)], (r0[0] - .0, ey, RIDGE + 3.4),
                  sides=6, color=DOME)
        return
    ops_w = [Opening(cu - .8, vT, 1.6, 3.13, .2, reveal="brick")]   # door + fan
    m.wall("brick", wW, ops_w, base, reveal_color=BRICK_D)
    m.wall("brick", wS, color=base)
    m.wall("brick", wN, color=base)
    for i in range(3, 12):
        m.wall("brick", Wall(ring[i], ring[i + 1], z0, EAVE), color=BRICK2)
    # east gable triangle, behind the apse dome
    m.tri("brick", np.array([[ex, r3[1], EAVE], [ex, r12[1], EAVE],
                             [ex, ey, RIDGE]]), None, base)

    # ---------------------------------------------------------------- roofs
    ye_s, ye_n = r2[1] - .35, r12[1] + .35
    x0, x1 = r0[0] - .35, ex
    m.quad("roof_metal", (x0, ye_s, EAVE), (x1, ye_s, EAVE), (x1, ey, RIDGE),
           (x0, ey, RIDGE), roofc)
    m.quad("roof_metal", (x1, ye_n, EAVE), (x0, ye_n, EAVE), (x0, ey, RIDGE),
           (x1, ey, RIDGE), roofc)
    m.quad("plaster", (x0, ye_s, EAVE - .28), (x1, ye_s, EAVE - .28),
           (x1, ye_s, EAVE), (x0, ye_s, EAVE), WHITE)
    m.quad("plaster", (x0, ye_n, EAVE), (x1, ye_n, EAVE), (x1, ye_n, EAVE - .28),
           (x0, ye_n, EAVE - .28), WHITE)
    m.box("roof_metal", ((x0 + x1) / 2, ey, RIDGE + .02),
          (x1 - x0, .34, .2), 0, ROOF_D)
    # apse half-dome
    hp = [(1.0, -.15), (.93, .45), (.78, .95), (.55, 1.5), (.28, 2.0),
          (.04, 2.35)]
    _half_dome(m, "roof_metal", ex, ey, EAVE, R_apse, .845, hp,
               16 if lod == 0 else 8, DOME)

    if lod == 1:
        # a few glass panels and the tower mass, nothing else
        for w, us in ((wS, (2.3, 6.2, 10.0, 13.4)), (wN, (2.3, 6.2, 10.0, 13.4))):
            for u in us:
                m.panel("glass", w, u - .45, vT + 1.6, .9, 2.6, .03, GLASS)
        m.panel("glass", wW, cu - 1.0, vT + 3.85, 2.0, 1.65, .03, GLASS)
        _tower(m, wW, r0, r2, lod, EAVE, RIDGE, trim, DOME, CROSS)
        _terrace(m, b, lod, T)
        return

    # ================================================= lod 0 detail =====
    # plinth (west wall split around the door)
    m.block("stone", wW, 0, 0, cu - .85, .92, 0, .05, PLINTH)
    m.block("stone", wW, cu + .85, 0, Lw - cu - .85, .92, 0, .05, PLINTH)
    for w in (wS, wN):
        m.block("stone", w, 0, 0, w.L, .92, 0, .05, PLINTH)
        # deep eaves cornice: closes the slot between wall and roof fascia
        m.block("plaster", w, 0, w.H - .36, w.L, .36, 0, .42, trim)
    for i in range(3, 12):
        w = Wall(ring[i], ring[i + 1], z0, EAVE)
        if w.L > 1.2:
            m.block("plaster", w, 0, w.H - .34, w.L, .3, 0, .08, WHITE2)

    # ---- west facade: the great white pointed arch
    v_spring = vT + 4.0
    v_apex = vT + 6.2
    _pointed(m, "brick", wW, cu, v_spring, 3.35, v_apex - v_spring, .55,
             .10, BRICK_D)
    _pointed(m, "plaster", wW, cu, v_spring, 3.35, v_apex - v_spring, .12,
             .13, trim)                      # thin white edge on the inner arc
    m.block("plaster", wW, cu - 3.85, vT, .5, v_spring - vT, 0, .12, trim)
    m.block("plaster", wW, cu + 3.35, vT, .5, v_spring - vT, 0, .12, trim)
    # recessed central bay: tall window above the door, brick arch over it
    _arc_band(m, "brick", wW, cu, vT + 5.5, 1.0, .3, 0, 180, 9, .06, BRICK_D)
    m.block("brick", wW, cu - 1.3, vT + 3.85, .3, 1.65, 0, .06, BRICK_D)
    m.block("brick", wW, cu + 1.0, vT + 3.85, .3, 1.65, 0, .06, BRICK_D)
    _arch_win(m, wW, cu - 1.0, vT + 3.85, 2.0, 1.65, 0, frame=WHITE2,
              detail=False)
    # wooden arched door with fanlight in the opening
    m.panel("door", wW, cu - .78, vT, 1.56, 2.3, -.16, WOOD)
    m.panel("glass", wW, cu - .6, vT + 1.35, .5, .85, -.15, "#6d7d8a")
    m.panel("glass", wW, cu + .1, vT + 1.35, .5, .85, -.15, "#6d7d8a")
    m.panel("brick", wW, cu - .8, vT + 2.28, 1.6, .87, -.05, BRICK_D)  # spandrel over the door
    _fan(m, "wood", wW, cu, vT + 2.9, .78, 0, 180, 8, -.16, "#5f452c")
    for k in (-1, 0, 1):                                    # fanlight bars
        m.block("wood", wW, cu + k * .3 - .03, vT + 2.9, .06, .78, -.17, -.14,
                WOOD)
    _arc_band(m, "brick", wW, cu, vT + 2.9, .95, .25, 0, 180, 9, .06, BRICK_D)
    _arc_band(m, "plaster", wW, cu, vT + 2.9, 1.22, .16, 0, 180, 9, .06, trim)  # inscription band
    # tall arched windows in the side bays, two tiers
    for sgn in (-1, 1):
        u = cu + sgn * 2.35 - .375
        _arch_win(m, wW, u, vT + 1.9, .75, 3.0, 0)
        _arch_win(m, wW, u + .075, vT + .9, .6, 1.35, 0)
    # icon niche in the gable, above the great arch
    v_n = vT + 6.85
    m.panel("flat", wW, cu - .5, v_n - .05, 1.0, .95, .04, "#4a3a30")
    _fan(m, "flat", wW, cu, v_n + .9, .45, 0, 180, 8, .04, "#4a3a30")
    m.panel("flat", wW, cu - .32, v_n + .08, .64, .7, .07, ICON)
    _fan(m, "flat", wW, cu, v_n + .78, .32, 0, 180, 8, .07, ICON)
    _fan(m, "flat", wW, cu, v_n + .6, .15, 0, 360, 10, .09, GOLD)
    m.block("flat", wW, cu - .02, v_n + .64, .04, .34, .09, .11, GOLD)
    m.block("plaster", wW, cu - .74, v_n - .05, .24, 1.0, .02, .1, trim)
    m.block("plaster", wW, cu + .5, v_n - .05, .24, 1.0, .02, .1, trim)
    # barge boards along the gable rakes + dark struts under the overhang
    for (ua, va) in ((0.0, EAVE - z0), (Lw, EAVE - z0)):
        ub, vb = Lw / 2.0, RIDGE - z0
        du, dv = ub - ua, vb - va
        L2 = math.hypot(du, dv)
        pu, pv = -dv / L2 * .55, du / L2 * .55
        if ua < ub:
            m.quad("plaster", wW.at(ua, va, .14), wW.at(ub, vb, .14),
                   wW.at(ub + pu, vb + pv, .14), wW.at(ua + pu, va + pv, .14),
                   trim)
        else:
            m.quad("plaster", wW.at(ua, va, .14), wW.at(ua + pu, va + pv, .14),
                   wW.at(ub + pu, vb + pv, .14), wW.at(ub, vb, .14), trim)
    # dark struts fanning from the tower base down onto the gable rakes
    xc = r0[0] - .22
    z_tower = EAVE + 2.2
    for sgn in (-1, 1):
        for dy, dz in ((4.05, EAVE + .15), (2.95, EAVE + 1.0),
                       (2.05, EAVE + 1.72)):
            m.tube("metal_dark",
                   [(xc, ey + sgn * 1.35, z_tower), (xc, ey + sgn * dy, dz)],
                   .06, 6, "#3f3a35")

    # ---- side walls: four tall arched windows each, near-black glass
    for w in (wS, wN):
        for u in (1.9, 5.7, 9.5, 13.3):
            _arch_win(m, w, u - .42, vT + 1.6, .84, 2.6, 0,
                      glass="#2a333d", mat="flat")
    # ---- apse: one narrow window on the east facet
    wA = Wall(ring[7], ring[8], z0, EAVE)
    if wA.L > 1.2:
        _arch_win(m, wA, wA.L / 2 - .28, vT + 1.7, .56, 1.9, 0,
                  glass="#2a333d", mat="flat")

    # ---- free-standing round-arch portal frames along the sides,
    # standing clear of the windows (photo: semicircular, not pointed)
    for w, sgn in ((wS, -1), (wN, 1)):
        for u in (3.8, 11.4):
            m.block("plaster", w, u - 1.3, 0, .3, vT + 2.6, .7, 1.0, trim)
            m.block("plaster", w, u + 1.0, 0, .3, vT + 2.6, .7, 1.0, trim)
            _arc_band(m, "plaster", w, u, vT + 2.6, 1.0, .3, 0, 180, 9, .85,
                      trim)

    _tower(m, wW, r0, r2, lod, EAVE, RIDGE, trim, DOME, CROSS)
    _terrace(m, b, lod, T)


def _tower(m, wW, r0, r2, lod, EAVE, RIDGE, trim, dome_c, cross_c):
    """White bell tower rising from the middle of the west gable."""
    tx = (r0[0] + r2[0]) / 2.0 - .15
    ty = (r0[1] + r2[1]) / 2.0
    s = 1.1
    ring = [(tx - s, ty - s), (tx + s, ty - s), (tx + s, ty + s),
            (tx - s, ty + s)]
    z_sh = EAVE + 2.55          # shaft starts above the icon niche
    z_top = z_sh + 3.2
    m.prism("plaster", ring, z_sh, z_top, color=trim)
    # slit window on the street face
    w = Wall((tx - s, ty + s), (tx - s, ty - s), z_sh, z_top)
    m.panel("flat", w, w.L / 2 - .12, 1.2, .24, 1.2, .03, "#4a443c")
    _fan(m, "flat", w, w.L / 2, 2.4, .12, 0, 180, 6, .03, "#4a443c")
    m.prism("plaster", [(tx - s - .12, ty - s - .12), (tx + s + .12, ty - s - .12),
                        (tx + s + .12, ty + s + .12), (tx - s - .12, ty + s + .12)],
            z_top, z_top + .22, color=trim)
    # open belfry: corner posts plus a middle post per face (wide openings)
    z_b = z_top + .22
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m.box("plaster", (tx + dx * .92, ty + dy * .92, (z_b + z_b + 1.28) / 2),
              (.19, .19, 1.28), 0, trim)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        m.box("plaster", (tx + dx * 1.0, ty + dy * 1.0, (z_b + z_b + 1.28) / 2),
              (.17, .17, 1.28), 0, trim)
    m.prism("plaster", [(tx - s - .12, ty - s - .12), (tx + s + .12, ty - s - .12),
                        (tx + s + .12, ty + s + .12), (tx - s - .12, ty + s + .12)],
            z_b + 1.28, z_b + 1.5, color=trim)
    # dark dome and cross
    m.revolve("roof_metal",
              [(.95, 0), (1.1, .3), (1.02, .7), (.76, 1.1), (.38, 1.42),
               (.12, 1.6), (.03, 1.72)],
              (tx, ty, z_b + 1.5), sides=10 if lod == 0 else 8, color=dome_c)
    zc = z_b + 1.5 + 1.5
    m.tube("metal_dark", [(tx, ty, zc - .05), (tx, ty, zc + .95)], .045, 6,
           cross_c)
    m.tube("metal_dark", [(tx - .26, ty, zc + .55), (tx + .26, ty, zc + .55)],
           .038, 6, cross_c)
    m.tube("metal_dark", [(tx - .17, ty, zc + .2), (tx + .17, ty, zc + .2)],
           .032, 5, cross_c)


def _terrace(m, b, lod, T):
    """Paved terrace over the whole footprint, kerb down to z0, step at the
    west portal."""
    m.polygon("paving", b.ring, T, (), TERRA)
    m.prism("kerb", b.ring, b.z0, T, top=False, color=KERB)
    xc = min(p[0] for p in b.ring)
    yc = sum(p[1] for p in b.ring) / len(b.ring)
    m.box("concrete", (xc - .4, yc, T - .08), (.8, 2.6, .16), 0, STEP)