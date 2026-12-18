"""Посолство на Куба - the Embassy of Cuba, Konstantin Shchorkelov 1 (Iztok, Sofia).

A modest 1970s diplomatic villa on a sloping lot: two storeys, 7.5 m to the parapet. The
ground storey is rough-cut buff stone ashlar; the first floor is clad in smooth cream stone
panels with open joints and a thin overhanging coping. Tall rectangular windows with white
frames and steel security grilles on both floors, an arched grated niche in the stone storey
of the south-east face, and at the south-west corner a first-floor terrace cantilevered over
the ground floor, screened by a cage of vertical steel bars with a railing in front and a
breeze-block screen wall at ground level below it. A Cuban flag on a pole rises from the
middle of the long north-west facade; two satellite dishes sit on the flat roof. The black
iron fencing of the lot belongs to the ground barriers module, not to this file.

Params: wall_color (panel storey), accent (stone storey), roof_color (coping)."""
import math
from ks import Wall, Opening

STONE = "#c3b69c"          # rough-cut buff ashlar of the ground storey
PLINTH = "#5f3a2c"         # red-brown painted band at the foot of the stone
PANEL = "#e0dacb"          # smooth cream cladding of the first floor
JOINT = "#a89f8e"          # shadow gap between the cladding panels
COPING = "#b3ada0"         # thin roof coping, shadow line
FRAME = "#e9e7e0"          # white window frames
GLASS = "#48565f"
DARK = "#33343a"
BAR = "#5b5c60"            # security grilles and the terrace bar cage
METAL = "#4b4c4f"
SLAB = "#cfc9ba"
BREEZE = "#cbc4b2"         # breeze-block screen wall
FLAG_R, FLAG_W, FLAG_B = "#c8102e", "#e8e6e0", "#1a3a7a"

H1 = 3.5                   # top of the stone storey above the ground floor
COP = 0.3                  # coping height
TERR_W = 2.0               # terrace cantilever, m
TERR_L3, TERR_L4 = 6.5, 6.5   # terrace runs along these two facades from the corner


def _disc(m, mat, w, cu, cv, rad, n, color, segs=8, a0=0.0, a1=2 * math.pi):
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(a0 + (a1 - a0) * k / segs),
                                            cv + rad * math.sin(a0 + (a1 - a0) * k / segs), n)
                               for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _arcband(m, mat, w, cu, cv, r0, r1, a0, a1, n0, n1, color, segs=6):
    Q = []
    for k in range(segs):
        ta, tb = a0 + (a1 - a0) * k / segs, a0 + (a1 - a0) * (k + 1) / segs
        p = lambda r, a, n: w.at(cu + r * math.cos(a), cv + r * math.sin(a), n)
        Q += [p(r1, ta, n1), p(r1, tb, n1), p(r0, tb, n1), p(r0, ta, n1)]
        Q += [p(r1, ta, n1), p(r0, ta, n1), p(r0, ta, n0), p(r1, ta, n0)]
        Q += [p(r1, tb, n0), p(r0, tb, n0), p(r0, tb, n1), p(r1, tb, n1)]
    m.tri(mat, Q, color=color)


def _grille(m, w, u, v, wd, h, bars=6):
    for k in range(bars):
        m.block("metal_dark", w, u + (k + .5) * wd / bars - .02, v, .04, h, -.12, -.06, BAR)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    vz = zg - z0
    wc = P.get("wall_color") or PANEL
    sc = P.get("accent") or STONE
    rc = P.get("roof_color") or COPING
    m.cover(b.id)
    n = len(ring)
    ctr = (sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n)
    r_avg = sum(math.dist(ctr, p) for p in ring) / n
    f = 1 + .22 / max(4.0, r_avg)
    cop = [(ctr[0] + (p[0] - ctr[0]) * f, ctr[1] + (p[1] - ctr[1]) * f) for p in ring]

    def walls(zlo, zhi):
        return [Wall(ring[i], ring[(i + 1) % n], zlo, zhi) for i in range(n)]

    # ------------------------------------------------------------ far away: massing only
    if lod == 2:
        m.prism("flat", ring, z0, zg + H1, color=sc, top_mat="flat", top_color=rc)
        m.prism("flat", ring, zg + H1, z1 - COP, color=wc, top_mat="flat", top_color=rc)
        m.prism("flat", cop, z1 - COP, z1, color=rc, top_mat="flat", top_color=rc)
        return

    # ------------------------------------------------------------ the two storeys
    if lod == 0:
        # ground storey: stone with the window openings cut
        se = [(i, w) for i, w in enumerate(walls(z0, zg + H1)) if w.n[0] > .5 and w.n[1] < -.5]
        i_se, w_se = max(se, key=lambda t: t[1].L)
        nb_se = max(1, round(w_se.L / 3.4))
        u_niche = 2 * w_se.L / nb_se - .6            # arched niche in a pier between windows
        for i, w in enumerate(walls(z0, zg + H1)):
            if w.L < 2.2:
                m.wall("stone", w, [], sc)
                continue
            nb = max(1, round(w.L / 3.4))
            ops = [Opening((k + .5) * w.L / nb - .65, vz + .9, 1.3, 1.9, .25) for k in range(nb)]
            if i == i_se:
                ops.append(Opening(u_niche, vz + .25, 1.2, 2.2, .3))
            m.wall("stone", w, ops, sc)
            m.block("plaster", w, 0, vz, w.L, .55, 0, .06, PLINTH)               # red-brown plinth
            for k in range(nb):
                u = (k + .5) * w.L / nb - .65
                m.panel("glass", w, u + .05, vz + .95, 1.2, 1.8, -.18, GLASS if (k + i) % 4 else DARK)
                _grille(m, w, u, vz + .9, 1.3, 1.9)
                m.block("stone", w, u - .1, vz + .76, 1.5, .14, 0, .06, sc)      # sill
                m.block("stone", w, u - .1, vz + 2.8, 1.5, .14, 0, .06, sc)      # lintel
        # panel storey: cream cladding, open joints, windows
        for i, w in enumerate(walls(zg + H1, z1 - COP)):
            if w.L < 2.2:
                m.wall("plaster", w, [], wc)
                continue
            nb = max(1, round(w.L / 3.2))
            ops = [Opening((k + .5) * w.L / nb - .75, .7, 1.5, 2.0, .22) for k in range(nb)]
            m.wall("plaster", w, ops, wc)
            nc = max(1, round(w.L / 2.2))                 # cladding panels, joints between
            for k in range(nc):
                for row in range(2):
                    v0 = .06 + row * (w.H - .12) / 2
                    m.block("plaster", w, k * w.L / nc + .04, v0, w.L / nc - .08,
                            (w.H - .12) / 2 - .06, 0, .045, wc)
            for k in range(nb):
                u = (k + .5) * w.L / nb - .75
                v = .7
                m.panel("glass", w, u + .06, v + .06, 1.38, 1.88, -.14,
                        GLASS if (k + i) % 3 else DARK)
                m.block("pvc", w, u - .1, v - .07, 1.7, .14, 0, .06, FRAME)
                m.block("pvc", w, u - .1, v + 2.0, 1.7, .14, 0, .06, FRAME)
                m.block("pvc", w, u - .1, v - .07, .14, 2.21, 0, .06, FRAME)
                m.block("pvc", w, u + 1.46, v - .07, .14, 2.21, 0, .06, FRAME)
                m.block("pvc", w, u - .12, v - .17, 1.74, .1, 0, .09, FRAME)    # sill
                m.block("pvc", w, u + .72, v, .06, 2.0, -.02, .03, FRAME)        # mullion
                if r.random() < .8:
                    _grille(m, w, u, v, 1.5, 2.0)
    else:
        m.prism("stone", ring, z0, zg + H1, color=sc, top_mat="flat", top_color=rc)
        m.prism("plaster", ring, zg + H1, z1 - COP, color=wc, top_mat="flat", top_color=rc)
        for i, w in enumerate(walls(z0, zg + H1)):
            if w.L < 2.2:
                continue
            nb = max(1, round(w.L / 3.4))
            for k in range(nb):
                m.panel("glass", w, (k + .5) * w.L / nb - .6, vz + .95, 1.2, 1.8, .03, DARK)
        for i, w in enumerate(walls(zg + H1, z1 - COP)):
            if w.L < 2.2:
                continue
            nb = max(1, round(w.L / 3.2))
            for k in range(nb):
                m.panel("glass", w, (k + .5) * w.L / nb - .7, .76, 1.4, 1.88, .03, DARK)
    # coping + flat roof: the coping overhangs the panels by ~20 cm, as in the photos
    m.prism("concrete", cop, z1 - COP, z1, color=rc, top_mat="concrete", top_color="#8f8b82")

    # ------------------------------------------------------------ arched grated niche, SE face
    if lod == 0:
        w = Wall(ring[i_se], ring[(i_se + 1) % n], z0, zg + H1)
        u0 = u_niche
        m.panel("door", w, u0, vz + .25, 1.2, 2.2, -.26, "#2e2c2a")            # dark recess
        _disc(m, "metal_dark", w, u0 + .6, vz + 2.45, .6, -.26, DARK, segs=8, a0=0, a1=math.pi)
        _arcband(m, "stone", w, u0 + .6, vz + 2.45, .6, .84, 0, math.pi, .02, .10, sc, segs=6)
        m.block("stone", w, u0 - .2, vz + .25, .2, 2.45, 0, .10, sc)           # jambs
        m.block("stone", w, u0 + 1.2, vz + .25, .2, 2.45, 0, .10, sc)
        for k in range(5):
            m.block("metal_dark", w, u0 + (k + .5) * 1.2 / 5 - .02, vz + .3, .04, 2.15, -.16, -.10, BAR)

    # ------------------------------------------------------------ cantilevered terrace with bar cage
    sw = [w for w in walls(z0, zg + H1) if w.n[0] < -.5 and w.n[1] < -.5]
    sd = [w for w in walls(z0, zg + H1) if w.n[0] > .5 and w.n[1] < -.5]
    if sw and sd:
        wa = max(sw, key=lambda w: w.L)                   # SW facade, runs towards the corner
        wb = max(sd, key=lambda w: w.L)                   # SE facade, runs from the corner
        if not (abs(wa.q[0] - wb.p[0]) < .01 and abs(wa.q[1] - wb.p[1]) < .01):
            if abs(wa.p[0] - wb.p[0]) < .01 and abs(wa.p[1] - wb.p[1]) < .01:
                wa = Wall(wa.q, wa.p, z0, zg + H1)
            elif abs(wa.q[0] - wb.q[0]) < .01 and abs(wa.q[1] - wb.q[1]) < .01:
                wb = Wall(wb.q, wb.p, z0, zg + H1)
        C = tuple(wa.q)
        f3 = min(TERR_L3, wa.L * .8) / wa.L
        f4 = min(TERR_L4, wb.L * .8) / wb.L
        A = (wa.p[0] + (wa.q[0] - wa.p[0]) * (1 - f3), wa.p[1] + (wa.q[1] - wa.p[1]) * (1 - f3))
        B = (wb.p[0] + (wb.q[0] - wb.p[0]) * f4, wb.p[1] + (wb.q[1] - wb.p[1]) * f4)
        nA, nB = wa.n, wb.n
        t = TERR_W / max(.5, 1 + nA[0] * nB[0] + nA[1] * nB[1])
        M = (C[0] + (nA[0] + nB[0]) * t, C[1] + (nA[1] + nB[1]) * t)     # outer corner
        O1 = (A[0] + nA[0] * TERR_W, A[1] + nA[1] * TERR_W)
        O2 = (B[0] + nB[0] * TERR_W, B[1] + nB[1] * TERR_W)
        poly = [A, C, B, O2, M, O1]
        zs = zg + H1
        m.prism("concrete", poly, zs - .35, zs, color=SLAB, top_mat="concrete", top_color="#bfb9aa")
        if lod == 0:
            for (p0, p1) in ((O1, M), (M, O2)):
                L = math.dist(p0, p1)
                wb2 = Wall(p0, p1, zs, zs + 3.15)
                nb = max(2, round(L / .25))
                for k in range(nb + 1):                                   # bar cage, set back
                    m.block("metal_dark", wb2, min(k * L / nb, L - .05), .1, .05, 3.0, -.42, -.36, BAR)
                m.block("metal_dark", wb2, 0, 3.02, L, .12, -.42, -.34, METAL)    # top of the cage
                m.block("metal_dark", wb2, 0, 1.02, L, .06, -.04, .04, METAL)     # railing rail
                m.block("metal_dark", wb2, 0, .12, L, .05, -.04, .04, METAL)
                nr = max(2, round(L / 1.6))
                for k in range(nr + 1):                                   # railing posts
                    m.block("metal_dark", wb2, min(k * L / nr, L - .06), 0, .06, 1.1, -.04, .04, METAL)
            for (p, pn) in ((O1, A), (O2, B)):                        # cage returns at the ends
                m.block("metal_dark", Wall(p, pn, zs, zs + 3.15), 0, .1, .05, 3.0, -.40, -.34, BAR)
            # breeze-block screen wall at the free end of the SW run: ribs only, so it reads open
            sw0 = .15
            for k in range(round(2.0 / .5)):
                m.block("plaster", wa, sw0 + k * .5, vz + .1, .1, H1 - .4, 0, .18, BREEZE)
            for k in range(1, round((H1 - .4) / .5)):
                m.block("plaster", wa, sw0, vz + .1 + k * .5 - .05, 2.0, .1, 0, .18, BREEZE)
        else:
            wb2 = Wall(O1, M, zs, zs + 3.15)
            m.panel("metal_dark", wb2, 0, .1, math.dist(O1, M), 3.0, 0, BAR)
            wb2 = Wall(M, O2, zs, zs + 3.15)
            m.panel("metal_dark", wb2, 0, .1, math.dist(M, O2), 3.0, 0, BAR)

    # ------------------------------------------------------------ Cuban flag on the NW facade
    nw = [w for w in walls(zg + H1, z1 - COP) if w.n[0] < -.5 and w.n[1] > .5]
    if nw:
        w = max(nw, key=lambda w: w.L)
        cu = w.L * .5
        m.tube("metal", [w.at(cu, w.H - .3, .25), w.at(cu, w.H + 2.6, .25)], .035, 5, "#9b978d")
        zf = w.H + 1.5
        sh = .21
        for k, col in enumerate((FLAG_B, FLAG_W, FLAG_B, FLAG_W, FLAG_B)):
            m.quad("fabric", w.at(cu - .05, zf - k * sh, .25), w.at(cu + 1.7, zf - k * sh, .25),
                   w.at(cu + 1.7, zf - (k + 1) * sh, .25), w.at(cu - .05, zf - (k + 1) * sh, .25), col)
        m.tri("fabric", [w.at(cu - .05, zf, .26), w.at(cu - .05, zf - 5 * sh, .26),
                         w.at(cu + .85, zf - 2.5 * sh, .26)], color=FLAG_R)
        _disc(m, "plastic", w, cu + .3, zf - 2.5 * sh, .12, .27, FLAG_W, segs=8)

    # ------------------------------------------------------------ roof dishes
    if lod == 0:
        ctr = (sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n)
        for (dx, dy, a, s) in ((2.0, -3.0, 2.4, 1.2), (-1.0, -4.0, 2.0, 1.0)):
            cx, cy = ctr[0] + dx, ctr[1] + dy
            nx, ny = math.cos(a), math.sin(a)
            ux, uy = -ny, nx
            ring2 = [(cx + nx * .25 * s + ux * s * math.cos(tt), cy + ny * .25 * s + uy * s * math.cos(tt),
                      z1 + .5 + s * math.sin(tt)) for tt in [2 * math.pi * j / 8 for j in range(9)]]
            c = (cx + nx * .25 * s, cy + ny * .25 * s, z1 + .5)
            m.tri("plastic", [p for j in range(8) for p in (c, ring2[j + 1], ring2[j])], color="#d8d5cd")
            m.tube("metal_dark", [(cx, cy, z1), c], .05, 4, METAL)